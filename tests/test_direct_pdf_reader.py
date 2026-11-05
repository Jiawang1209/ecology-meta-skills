"""Owned synthetic executables; physical PDF adapter contracts only."""
import copy
from contextlib import ExitStack
from types import SimpleNamespace
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import test_batch_jobs
try:
    import direct_pdf_reader as pdf
except ImportError:
    pdf = None


REAL_RUN = pdf._run if pdf else None


def controlled_versions(case, directory, *, version='synthetic 1'):
    """Test controller responses for exact owned -v commands, never binding data.

    Hashes, resolver, schema, source and info/page processes remain production.
    Isolated replay children receive no patch and execute the actual same bytes.
    """
    responses = {(str((directory/name).resolve()), '-v'):
                 {'stdout': (version+'\n').encode(), 'stderr': b''}
                 for name in ('pdfinfo', 'pdftotext')}
    calls = []
    def transport(argv, budget, *, stage, physical_page=None):
        key = tuple(str(value) for value in argv)
        if key not in responses or stage != 'source':
            return REAL_RUN(argv, budget, stage=stage, physical_page=physical_page)
        value = responses[key]
        size = len(value['stdout']) + len(value['stderr'])
        budget.charge_output(size, stage, physical_page)
        if size > budget.limits['max_process_output_bytes']:
            raise pdf.PdfReadError('process_output_limit', stage, physical_page)
        calls.append(key)
        return dict(value)
    context = patch.object(pdf, '_run', side_effect=transport)
    context.start();case.addCleanup(context.stop)
    return SimpleNamespace(calls=calls, responses=responses, stop=context.stop)


class SimulatedTransport:
    """Virtual host boundary around production _run; one real Budget is shared."""
    def __init__(self, steps, *, cleanup_delay=0):
        self.steps=list(steps);self.now=0.;self.launches=[];self.children=[]
        self.pending={};self.next_fd=10000;self.cleanup_delay=cleanup_delay
        self.clock=SimpleNamespace(monotonic=lambda:self.now,sleep=self.sleep)

    def sleep(self, amount):self.now+=max(0,amount)

    def __enter__(self):
        owner=self
        class Stream:
            def __init__(self, data):
                self.fd=owner.next_fd;owner.next_fd+=1
                owner.pending[self.fd]=data
            def fileno(self):return self.fd
            def close(self):pass
        class Child:
            def __init__(self, step):
                self.pid=424242+len(owner.children);self.returncode=None
                self.stdout=Stream(step.get('stdout',b''));self.stderr=Stream(step.get('stderr',b''))
                self.step=step;self.ready_at=owner.now+step.get('delay',0)
            def wait(self,timeout=None):
                self.returncode=self.step.get('status',0);return self.returncode
        def launch(argv, **kwargs):
            owner.launches.append(list(map(str,argv)))
            if not owner.steps:raise AssertionError('Unexpected later command')
            step=owner.steps.pop(0)
            if 'unavailable' in step:raise OSError('owned unavailable')
            child=Child(step);owner.children.append(child);return child
        class Selector:
            def __init__(self):self.keys={};self.child=owner.children[-1]
            def register(self,stream,event,name):self.keys[stream.fileno()]=SimpleNamespace(fileobj=stream,fd=stream.fileno(),data=name)
            def unregister(self,stream):self.keys.pop(stream.fileno())
            def get_map(self):return self.keys
            def select(self,timeout):
                owner.now+=min(max(0,self.child.ready_at-owner.now),timeout)
                if owner.now+1e-12<self.child.ready_at:return []
                return [(key,1) for key in list(self.keys.values())]
            def close(self):pass
        def read(fd, count):
            value=owner.pending[fd];owner.pending[fd]=b'';return value
        def killpg(pid,sig):
            if sig==0:raise ProcessLookupError()
        cleanup=pdf._cleanup
        def finish(child,budget):cleanup(child,budget);owner.now+=owner.cleanup_delay
        self.stack=ExitStack()
        for context in (patch.object(pdf,'time',self.clock),patch.object(pdf,'_run',REAL_RUN),
                        patch.object(pdf.subprocess,'Popen',side_effect=launch),
                        patch.object(pdf.selectors,'DefaultSelector',Selector),
                        patch.object(pdf.os,'set_blocking',return_value=None),
                        patch.object(pdf.os,'read',side_effect=read),
                        patch.object(pdf.os,'killpg',side_effect=killpg),
                        patch.object(pdf,'_cleanup',side_effect=finish)):
            self.stack.enter_context(context)
        return self

    def __exit__(self,*exc):return self.stack.__exit__(*exc)


class DirectPdfReaderTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(pdf, 'bounded direct PDF helper missing')
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve();self.bin=self.root/'bin';self.bin.mkdir()
        self.source=self.root/'source.pdf';self.source.write_bytes(b'%PDF-owned-synthetic\n')
        self.pin=dict(path='inputs/source.pdf',sha256=hashlib.sha256(self.source.read_bytes()).hexdigest(),bytes=self.source.stat().st_size)
        self.tools(self.bin)
        self.env=patch.dict(os.environ,PATH=str(self.bin));self.env.start();self.addCleanup(self.env.stop)
        self.version_transport=controlled_versions(self,self.bin)


    def tools(self, directory, *, pages=None, info='Pages: 3\n', version='synthetic 1', extra=''):
        pages=pages or ['Cover  i\n\n','Café -1.20e-3  printed 7\n','\f']
        for name in ('pdfinfo','pdftotext'):
            body=('import sys,os,time\nfrom pathlib import Path\n'
                  +'if "-v" in sys.argv:\n print('+repr(version)+');sys.exit(0)\n'
                  +extra+'\n'
                  +('sys.stdout.buffer.write('+repr(info.encode())+')\n' if name=='pdfinfo' else 'pages='+repr(pages)+'\nsys.stdout.buffer.write(pages[int(sys.argv[sys.argv.index("-f")+1])-1].encode("utf-8"))\n'))
            # This script declares the actual synthetic version protocol.
            # Contract tests use explicit transport isolation for host startup;
            # the named real version test executes it with the normal budget.
            script=('#!/bin/sh\nif [ "$1" = "-v" ]; then printf "%s\\n" '
                    +shlex.quote(version)+'; exit 0; fi\nexec '
                    +shlex.quote(str(Path(sys.executable).resolve()))+' -S -c '
                    +shlex.quote(body)+' "$@"\n')
            path=directory/name;path.write_text(script);path.chmod(0o755)

    def read(self, **kw):
        return pdf.read_pdf(self.source,pdf.reader_options(),pdf.reader_limits(kw.get('limits')),kw.get('binding') or pdf.capture_execution(),self.pin)

    def test_exact_configuration_and_strict_numeric_limits(self):
        options=pdf.reader_options();self.assertEqual(options['ocr'],'not_performed');self.assertEqual(options['line_rule'],'split_LF_retain_final_empty')
        self.assertEqual(pdf.reader_options(options,snapshot=True),options)
        for mutate in (lambda x:x.update(argv=['evil']),lambda x:x.update(ocr='automatic')):
            x=copy.deepcopy(options);mutate(x)
            with self.assertRaises(ValueError):pdf.reader_options(x,snapshot=True)
        limits=pdf.reader_limits();self.assertEqual(limits['wall_timeout_ms'],60000)
        for value in (True,0,-1,1.1,float('nan'),600001):
            x=dict(limits,wall_timeout_ms=value)
            with self.assertRaises(ValueError):pdf.reader_limits(x,snapshot=True)
        for x in ({},dict(limits,extra=1),dict(limits,process_timeout_ms=60000,wall_timeout_ms=10)):
            with self.assertRaises(ValueError):pdf.reader_limits(x,snapshot=True)

    def test_capture_schema_and_physical_pages_preserve_empty_lines_unicode(self):
        binding=pdf.capture_execution();self.assertEqual(set(binding),{'schema_version','interpreter','tools','capture_limits'})
        self.assertEqual(pdf.validate_execution_binding(binding),binding)
        data=self.read(binding=binding)
        self.assertEqual((data['status'],data['complete'],data['physical_page_count']),('partial',False,3))
        self.assertEqual([p['physical_page'] for p in data['pages']],[1,2,3])
        self.assertEqual([x['text'] for x in data['pages'][0]['lines']],['Cover  i','',''])
        self.assertEqual(data['pages'][1]['lines'][0]['text'],'Café -1.20e-3  printed 7')
        self.assertEqual(data['pages'][2]['lines'],[dict(line_number=1,text='')])
        self.assertEqual(data['warnings'],[dict(code='empty_page_text_no_ocr',physical_page=3)])
        self.assertNotIn(str(self.source),json.dumps(data));self.assertNotIn('synthetic 1',json.dumps(data))
        self.assertEqual(set(data),{'format','format_reader','status','complete','options','limits','backend','review','physical_page_count','pages','scope','warnings','ocr','table_extraction','image_extraction','missing_dependencies','error'})

    def test_execution_argv_and_environment_come_from_current_code(self):
        commands=[];original=pdf.subprocess.Popen
        def launch(argv,**kwargs):
            commands.append((list(argv),kwargs));return original(argv,**kwargs)
        with patch.object(pdf.subprocess,'Popen',side_effect=launch):self.read()
        self.assertTrue(commands)
        for argv,kwargs in commands:
            self.assertIn(argv[0],[str((self.bin/name).resolve()) for name in pdf.TOOLS])
            self.assertIs(kwargs['shell'],False);self.assertIs(kwargs['start_new_session'],True)
            self.assertEqual(kwargs['env']['LC_ALL'],'C');self.assertEqual(kwargs['env']['LANG'],'C')
            self.assertEqual(kwargs['stdin'],subprocess.DEVNULL)
        pages=[argv for argv,_ in commands if '-f' in argv]
        self.assertEqual([argv[argv.index('-f')+1] for argv in pages],['1','2','3'])

    def test_textful_complete_and_terminal_ff_rules(self):
        self.tools(self.bin,pages=['a\f','b','c\n\f']);self.assertEqual(self.read()['status'],'read')
        self.tools(self.bin,pages=['a\f\f','b','c']);data=self.read()
        self.assertEqual(data['error']['code'],'page_separator_invalid');self.assertEqual(data['pages'],[])

    def test_fixed_resolver_rejects_path_switch_and_artifact_selected_program(self):
        binding=pdf.capture_execution();other=self.root/'other';other.mkdir();marker=self.root/'marker'
        self.tools(other)
        for name in pdf.TOOLS:
            path=other/name;path.write_text(path.read_text().replace('import sys,os,time\n','import sys,os,time\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n'))
        with patch.dict(os.environ,PATH=str(other)):
            with self.assertRaises(pdf.PdfBindingError) as error:pdf.verify_execution(binding,budget=pdf.Budget(pdf.reader_limits()))
            self.assertEqual(error.exception.code,'tool_identity_mismatch')
        self.assertFalse(marker.exists())
        forged=copy.deepcopy(binding);forged['tools']['pdfinfo']['absolute_path']=str(other/'pdfinfo')
        forged['tools']['pdfinfo']['sha256']=hashlib.sha256((other/'pdfinfo').read_bytes()).hexdigest();forged['tools']['pdfinfo']['bytes']=(other/'pdfinfo').stat().st_size
        with self.assertRaises(pdf.PdfBindingError):pdf.verify_execution(forged,budget=pdf.Budget(pdf.reader_limits()))
        self.assertFalse(marker.exists())

    def test_binding_schema_identity_and_version_mismatch_propagate(self):
        binding=pdf.capture_execution()
        for mutate,code in ((lambda b:b['tools'].update(evil={}), 'binding_schema'),(lambda b:b['tools']['pdfinfo'].update(absolute_path='relative'),'binding_schema'),(lambda b:b['tools']['pdfinfo'].update(status='absent'),'binding_schema'),(lambda b:b['interpreter'].update(sha256='0'*64),'interpreter_identity_mismatch'),(lambda b:b['tools']['pdfinfo'].update(version='synthetic other'),'tool_version_mismatch')):
            b=copy.deepcopy(binding);mutate(b)
            with self.subTest(code=code),self.assertRaises(pdf.PdfBindingError) as err:self.read(binding=b)
            self.assertEqual(err.exception.code,code)
        self.source.write_bytes(b'changed')
        with self.assertRaises(pdf.PdfBindingError) as err:self.read(binding=binding)
        self.assertEqual(err.exception.code,'source_identity_mismatch')

    def test_absent_tools_are_frozen_and_requirements_do_not_execute(self):
        with patch.dict(os.environ,PATH=str(self.root/'absent')):
            binding=pdf.capture_execution();data=self.read(binding=binding)
            self.assertEqual(data['missing_dependencies'],['pdfinfo','pdftotext']);self.assertEqual(data['status'],'dependency_missing')
            with patch.object(pdf,'_run',side_effect=AssertionError('no version process')):
                self.assertTrue(all(x['matches_frozen_pin'] for x in pdf.current_requirements(binding)))
        with self.assertRaises(pdf.PdfBindingError):pdf.verify_execution(binding,budget=pdf.Budget(pdf.reader_limits()))

    def test_inventory_and_text_limits_are_atomic(self):
        binding=pdf.capture_execution()
        probes=[dict(stdout=b'synthetic 1\n') for _ in range(2)]
        for info,code in [('Pages: 0\n','page_inventory_failed'),('Pages: 3\nPages: 3\n','page_inventory_failed'),('Pages: 1001\n','page_count_limit')]:
            with SimulatedTransport(probes+[dict(stdout=info.encode())]) as sim:data=self.read(binding=binding)
            self.assertEqual(data['error'],dict(code=code,stage='page_inventory',physical_page=None,exit_status=None))
            self.assertEqual(len(sim.launches),3);self.assertEqual(data['pages'],[])
        pages=[b'Cover  i\n\n','Café -1.20e-3  printed 7\n'.encode(),b'\f']
        for changes,code,page in [({'max_page_text_bytes':10,'max_line_bytes':10},'page_text_limit',2),({'max_lines':2},'line_count_limit',1),({'max_line_bytes':3},'line_bytes_limit',1),({'max_text_bytes':30,'max_page_text_bytes':30,'max_line_bytes':30},'document_text_limit',2)]:
            with self.subTest(code=code):
                steps=probes+[dict(stdout=b'Pages: 3\n')]+[dict(stdout=value) for value in pages]
                with SimulatedTransport(steps) as sim:data=self.read(binding=binding,limits=pdf.reader_limits(changes))
                self.assertEqual(data['error'],dict(code=code,stage='page_text',physical_page=page,exit_status=None))
                self.assertEqual(len(sim.launches),3+page)
                self.assertEqual(data['pages'],[]);self.assertEqual(data['scope'],[]);self.assertEqual(data['warnings'],[])

    def test_runner_combines_streams_and_document_ledger_includes_probes(self):
        # Pure accounting assertions isolate OS lifecycle uncertainty; actual
        # owned-process overflow/timeout/critical cleanup have separate tests.
        limits=pdf.reader_limits(dict(max_process_output_bytes=10,max_total_output_bytes=100,max_text_bytes=100,max_page_text_bytes=100,max_line_bytes=100))
        with SimulatedTransport([dict(stdout=b'a'*6,stderr=b'b'*6)]) as sim:
            budget=pdf.Budget(limits)
            with self.assertRaises(pdf.PdfReadError) as error:pdf._run(['owned'],budget,stage='page_text',physical_page=2)
            self.assertEqual((error.exception.code,error.exception.stage,error.exception.physical_page,error.exception.exit_status),('process_output_limit','page_text',2,None))
            self.assertEqual(budget.total_output_bytes,12);self.assertEqual(sim.launches,[['owned']])
        binding=pdf.capture_execution();budget=pdf.Budget(pdf.reader_limits())
        pdf.verify_execution(binding,budget=budget);self.assertEqual(budget.total_output_bytes,24)
        limits=pdf.reader_limits(dict(max_total_output_bytes=30,max_process_output_bytes=30,max_text_bytes=30,max_page_text_bytes=30,max_line_bytes=30))
        budgets=[];real_budget=pdf.Budget
        def observe(value):
            budget=real_budget(value);budgets.append(budget);return budget
        steps=[dict(stdout=b'synthetic 1\n') for _ in range(2)]+[dict(stdout=b'Pages: 3\n')]
        with SimulatedTransport(steps) as sim,patch.object(pdf,'Budget',side_effect=observe):data=self.read(limits=limits,binding=binding)
        self.assertEqual(data['error'],dict(code='document_output_limit',stage='page_inventory',physical_page=None,exit_status=None))
        self.assertEqual(len(budgets),1);self.assertEqual(budgets[0].total_output_bytes,33)
        self.assertEqual(len(sim.launches),3);self.assertEqual(data['pages'],[]);self.assertEqual(data['scope'],[]);self.assertEqual(data['warnings'],[])

    def test_source_limit_invalid_utf8_and_constant_process_error_raw_are_exact(self):
        binding=pdf.capture_execution();data=self.read(binding=binding,limits=pdf.reader_limits(dict(max_bytes=1)))
        self.assertEqual(data['error'],dict(code='source_bytes_limit',stage='source',physical_page=None,exit_status=None));self.assertEqual(data['pages'],[])
        self.tools(self.bin,extra='sys.exit(7)');binding=pdf.capture_execution();first=self.read(binding=binding);self.assertEqual(first,self.read(binding=binding))
        self.assertEqual(first['error'],dict(code='process_failed',stage='page_inventory',physical_page=None,exit_status=7));self.assertIsNone(first['physical_page_count'])
        self.tools(self.bin,extra='sys.stdout.buffer.write(b"\\xff");sys.exit(0)');data=self.read()
        self.assertEqual(data['error']['code'],'invalid_utf8');self.assertEqual(data['scope'],[]);self.assertEqual(data['warnings'],[])
        budget=pdf.Budget(pdf.reader_limits())
        with self.assertRaises(pdf.PdfReadError) as error:pdf._run([str(self.root/'nonexistent')],budget,stage='page_text')
        self.assertEqual(error.exception.code,'process_unavailable')

    def test_process_timeout_document_timeout_and_nonzero_are_stable(self):
        for wall,process,delay,code in [(300,100,.2,'process_timeout'),(100,100,.2,'document_timeout')]:
            with self.subTest(code=code),SimulatedTransport([dict(delay=delay)]) as sim:
                budget=pdf.Budget(pdf.reader_limits(dict(wall_timeout_ms=wall,process_timeout_ms=process)))
                with self.assertRaises(pdf.PdfReadError) as error:pdf._run(['owned'],budget,stage='page_text',physical_page=2)
                self.assertEqual((error.exception.code,error.exception.stage,error.exception.physical_page,error.exception.exit_status),(code,'page_text',2,None))
                self.assertEqual(sim.launches,[['owned']])
        # Nonzero is an actual process assertion with normal startup allowance.
        with patch.object(pdf,'_run',REAL_RUN),self.assertRaises(pdf.PdfReadError) as error:
            pdf._run([sys.executable,'-S','-c','raise SystemExit(7)'],pdf.Budget(pdf.reader_limits()),stage='page_text',physical_page=2)
        self.assertEqual((error.exception.code,error.exception.exit_status),('process_failed',7))

    def test_successful_process_cannot_return_after_cleanup_exhausts_document_deadline(self):
        with SimulatedTransport([dict(stdout=b'ok')],cleanup_delay=.11):
            budget=pdf.Budget(pdf.reader_limits(dict(wall_timeout_ms=100,process_timeout_ms=100)))
            with self.assertRaises(pdf.PdfReadError) as error:pdf._run(['owned'],budget,stage='page_text')
            self.assertEqual(error.exception.code,'document_timeout')

    def test_cumulative_document_deadline_is_not_reset_per_process(self):
        with SimulatedTransport([dict(delay=.06),dict(delay=.06)]) as sim:
            budget=pdf.Budget(pdf.reader_limits(dict(wall_timeout_ms=100,process_timeout_ms=80)))
            pdf._run(['one'],budget,stage='page_text',physical_page=1)
            with self.assertRaises(pdf.PdfReadError) as error:pdf._run(['two'],budget,stage='page_text',physical_page=2)
            self.assertEqual((error.exception.code,error.exception.stage,error.exception.physical_page),('document_timeout','page_text',2))
            self.assertEqual(sim.launches,[['one'],['two']])

    def test_real_grandchild_group_is_killed_before_late_sentinel(self):
        self._real_ready_grandchild('process_output_limit')

    def test_real_process_deadline_kills_orphan_group_after_ready(self):
        self._real_ready_grandchild('process_timeout')

    def _real_ready_grandchild(self, fault):
        ready=self.root/'ready.json';trigger=self.root/'trigger';armed=self.root/'armed.json';marker=self.root/'late'
        child_code=('import os,time,json;from pathlib import Path;'
                    +'ready=Path('+repr(str(ready))+');tmp=ready.with_suffix(".tmp");'
                    +'tmp.write_text(json.dumps(dict(parent=os.getppid(),child=os.getpid())));tmp.replace(ready);'
                    +'trigger=Path('+repr(str(trigger))+');armed=Path('+repr(str(armed))+');marker=Path('+repr(str(marker))+')\n'
                    +'while not trigger.exists():time.sleep(.005)\n'
                    +'tmp=armed.with_suffix(".tmp");tmp.write_text(json.dumps(dict(child=os.getpid(),trigger_seen=True)));tmp.replace(armed)\n'
                    +('os.write(1,b"X"*256)\n' if fault=='process_output_limit' else '')
                    +'time.sleep(.4);marker.touch()')
        parent=('import subprocess,sys,time;from pathlib import Path;'
                +'p=subprocess.Popen([sys.executable,"-S","-c",'+repr(child_code)+']);'
                +'ready=Path('+repr(str(ready))+')\n'
                +'while not ready.exists():time.sleep(.005)\n')
        limits=pdf.reader_limits(dict(max_process_output_bytes=64,max_total_output_bytes=1024,max_text_bytes=1024,max_page_text_bytes=1024,max_line_bytes=1024))
        self.assertEqual((limits['process_timeout_ms'],limits['wall_timeout_ms']),(15000,60000))
        real_monotonic=time.monotonic;real_sleep=time.sleep;offset=[0.]
        clock=SimpleNamespace(monotonic=lambda:real_monotonic()+offset[0],sleep=real_sleep)
        budget=pdf.Budget(limits);original_deadline=budget.deadline;original_limits=dict(budget.limits)
        observations=[];owned=[];handshake={};armed_observation={};cleanup_times=[];cleanup_entry=[]
        real_kill=os.killpg;real_popen=subprocess.Popen;real_selector=pdf.selectors.DefaultSelector;real_cleanup=pdf._cleanup
        def launch(*args,**kwargs):
            child=real_popen(*args,**kwargs);owned.append(child);return child
        def observe(pgid,sig):
            try:result=real_kill(pgid,sig);observations.append((pgid,sig,0));return result
            except OSError as error:observations.append((pgid,sig,error.errno));raise
        started=real_monotonic()
        class ReadySelector(real_selector):
            def select(inner,timeout=None):
                if not trigger.exists() and real_monotonic()-started>=15:self.fail('Fixture readiness exceeded unchanged startup allowance')
                if ready.exists() and not handshake and owned[0].poll()==0:
                    handshake.update(json.loads(ready.read_text()))
                    self.assertEqual(handshake['parent'],owned[0].pid)
                    self.assertEqual(owned[0].returncode,0)
                    os.kill(handshake['child'],0)
                    self.assertEqual(os.getpgid(handshake['child']),owned[0].pid)
                    self.assertTrue(inner.get_map(),'Orphan must still hold the runner pipes')
                    self.assertFalse(marker.exists())
                    handshake.update(parent_exit_before_trigger=0,grandchild_alive_before_trigger=True,pipe_channels_open=len(inner.get_map()),trigger_real_monotonic=real_monotonic())
                    trigger.write_text('arm only after ready and parent exit')
                if armed.exists() and not armed_observation:
                    armed_observation.update(json.loads(armed.read_text()))
                    self.assertEqual(armed_observation,dict(child=handshake['child'],trigger_seen=True))
                    if fault=='process_timeout':
                        # Advance only the module-local clock after real armed ack.
                        # The original Budget deadline/limits/grant are untouched.
                        offset[0]=limits['process_timeout_ms']/1000+.01
                return super().select(timeout)
        def measured_cleanup(child,value):
            entry=dict(parent_returncode=child.poll(),armed_exists=armed.exists())
            if armed.exists():entry['armed']=json.loads(armed.read_text())
            cleanup_entry.append(entry);begin=real_monotonic()
            try:return real_cleanup(child,value)
            finally:cleanup_times.append(real_monotonic()-begin)
        outcome=None
        try:
            try:
                with patch.object(pdf,'_run',REAL_RUN),patch.object(pdf,'time',clock),patch.object(pdf.os,'killpg',side_effect=observe),patch.object(pdf.subprocess,'Popen',side_effect=launch),patch.object(pdf.selectors,'DefaultSelector',ReadySelector),patch.object(pdf,'_cleanup',side_effect=measured_cleanup):
                    pdf._run([sys.executable,'-S','-c',parent],budget,stage='page_text')
            except pdf.PdfReadError as error:
                self.assertEqual((error.code,error.stage),(fault,'page_text'));outcome=error.code
                self.assertTrue(any(sig==0 and err==3 for _,sig,err in observations),'Ordinary error requires ESRCH')
            except pdf.PdfCleanupError as error:
                self.assertEqual(error.code,'cleanup_failed');outcome=error.code
                failures=[err for _,sig,err in observations if sig==0 and err not in (0,3)]
                if failures:self.assertTrue(all(err==failures[0] for err in failures),'Observation errno must be explicit and consistent')
                else:self.assertGreaterEqual(cleanup_times[0],limits['cleanup_timeout_ms']/1000,'Live group must exhaust its finite observation window')
            else:self.fail('Triggered fault must reject')
            self.assertTrue(handshake,'Ready timeout is a failure, not a skip or retry')
            self.assertTrue(trigger.exists());self.assertLessEqual(handshake['trigger_real_monotonic']-started,15)
            self.assertEqual(budget.total_output_bytes,256 if fault=='process_output_limit' else 0)
            self.assertEqual(budget.deadline,original_deadline);self.assertEqual(budget.limits,original_limits)
            self.assertEqual(cleanup_entry[0]['parent_returncode'],0,'Parent must already have exited before cleanup')
            self.assertTrue(cleanup_entry[0]['armed_exists']);self.assertEqual(cleanup_entry[0]['armed'],dict(child=handshake['child'],trigger_seen=True))
            if fault=='process_timeout':self.assertTrue(armed_observation);self.assertEqual(offset[0],15.01)
            self.assertEqual(len(owned),1);self.assertEqual(owned[0].returncode,0)
            self.assertLessEqual(cleanup_times[0],2*limits['cleanup_timeout_ms']/1000+.5)
            end=real_monotonic()+1
            while True:
                try:os.kill(handshake['child'],0)
                except ProcessLookupError:break
                if real_monotonic()>=end:self.fail('Grandchild disappearance not proven')
                real_sleep(.01)
            real_sleep(.42);self.assertFalse(marker.exists())
            print(json.dumps(dict(test='real_ready_orphan_grandchild',fault=fault,outcome=outcome,handshake=handshake,armed=cleanup_entry[0]['armed'],parent_reaped=True,grandchild_absent=True,sentinel_absent=True,clock_offset=offset[0],budget_deadline_unchanged=budget.deadline==original_deadline,cleanup_seconds=cleanup_times[0],killpg_observations=observations)))
        finally:
            for child in owned:
                try:real_kill(child.pid,9)
                except (ProcessLookupError,PermissionError):pass
                child.wait(timeout=1)

    def test_binary_mutation_same_path_and_source_change_during_parse_are_rejected(self):
        binding=pdf.capture_execution();tool=self.bin/'pdfinfo';tool.write_text(tool.read_text()+'# changed bytes\n')
        with self.assertRaises(pdf.PdfBindingError) as err:self.read(binding=binding)
        self.assertEqual(err.exception.code,'tool_identity_mismatch')
        self.tools(self.bin,extra='Path('+repr(str(self.source))+').write_bytes(b"changed source")')
        with self.assertRaises(pdf.PdfBindingError) as err:self.read()
        self.assertEqual(err.exception.code,'source_identity_mismatch')

    def test_verify_detects_same_bytes_stat_change_during_probe(self):
        binding=pdf.capture_execution();real=pdf._probe
        def probe(path,budget,name):
            result=real(path,budget,name)
            if name=='pdfinfo':os.utime(self.bin/'pdftotext',None)
            return result
        with patch.object(pdf,'_probe',side_effect=probe),self.assertRaises(pdf.PdfBindingError) as err:pdf.verify_execution(binding,budget=pdf.Budget(pdf.reader_limits()))
        self.assertEqual(err.exception.code,'tool_identity_mismatch')

    def test_unproven_reap_and_live_group_are_finite_critical_errors(self):
        real_popen=pdf.subprocess.Popen;real_kill=pdf.os.killpg
        for mode in ('wait','group'):
            owned=[];budget=pdf.Budget(pdf.reader_limits(dict(cleanup_timeout_ms=20)))
            def launch(*a,**kw):
                p=real_popen(*a,**kw);owned.append((p,p.wait))
                if mode=='wait':p.wait=lambda **kw:(_ for _ in ()).throw(subprocess.TimeoutExpired('owned',kw.get('timeout')))
                return p
            def group(pgid,sig):
                if mode=='group' and sig==0:return None
                return real_kill(pgid,sig)
            cleanup_times=[];real_cleanup=pdf._cleanup
            def measured(child,value):
                started=time.monotonic()
                try:return real_cleanup(child,value)
                finally:cleanup_times.append(time.monotonic()-started)
            try:
                with patch.object(pdf.subprocess,'Popen',side_effect=launch),patch.object(pdf.os,'killpg',side_effect=group),patch.object(pdf,'_cleanup',side_effect=measured),self.assertRaises(pdf.PdfCleanupError):pdf._run([sys.executable,'-S','-c','pass'],budget,stage='page_text')
                self.assertLessEqual(cleanup_times[0],.04+.15)
            finally:
                for child,wait in owned:
                    child.wait=wait
                    if child.poll() is None:
                        try:real_kill(child.pid,9)
                        except ProcessLookupError:pass
                    wait(timeout=1)

    def test_cleanup_error_is_critical_and_propagates_from_read(self):
        self.assertEqual(pdf.PdfCleanupError.__bases__,(Exception,))
        binding=pdf.capture_execution()
        with patch.object(pdf,'_run',side_effect=pdf.PdfCleanupError()):
            with self.assertRaises(pdf.PdfCleanupError):self.read(binding=binding)
        real=pdf.os.killpg
        def fail_probe(pgid,signal):
            if signal==0:raise PermissionError('owned injected observation failure')
            return real(pgid,signal)
        with patch.object(pdf.os,'killpg',side_effect=fail_probe):
            with self.assertRaises(pdf.PdfCleanupError):pdf._run([sys.executable,'-c','pass'],pdf.Budget(pdf.reader_limits(dict(cleanup_timeout_ms=30))),stage='page_text')

    def test_real_owned_version_transport_normal_reader_budget(self):
        """No version stub: actual runner/probe, ordinary 15s startup budget."""
        commands=[];children=[];real_popen=subprocess.Popen
        def launch(argv,**kwargs):
            commands.append((list(argv),kwargs));child=real_popen(argv,**kwargs);children.append(child);return child
        before=list(self.version_transport.calls);path=(self.bin/'pdfinfo').resolve()
        budget=pdf.Budget(pdf.reader_limits())
        self.assertEqual((budget.limits['process_timeout_ms'],budget.limits['wall_timeout_ms']),(15000,60000))
        with patch.object(pdf,'_run',REAL_RUN),patch.object(pdf.subprocess,'Popen',side_effect=launch):
            raw=pdf._run([str(path),'-v'],budget,stage='source')
            version=pdf._probe(path,budget,'pdfinfo')
        self.assertEqual(raw,dict(stdout=b'synthetic 1\n',stderr=b''));self.assertEqual(version,'synthetic 1')
        self.assertEqual(budget.total_output_bytes,24);self.assertEqual(self.version_transport.calls,before)
        self.assertEqual([argv for argv,_ in commands],[[str(path),'-v']]*2)
        for argv,kwargs in commands:
            self.assertTrue(Path(argv[0]).is_absolute());self.assertIs(kwargs['start_new_session'],True);self.assertIs(kwargs['shell'],False)
            self.assertEqual((kwargs['env']['LANG'],kwargs['env']['LC_ALL']),('C','C'))
        self.assertTrue(all(child.returncode==0 for child in children))

    def test_controlled_version_boundary_is_exact_owned_and_restores(self):
        before=list(self.version_transport.calls)
        with self.assertRaises(pdf.PdfReadError) as error:pdf._run([str(self.root/'unknown'),'-v'],pdf.Budget(pdf.reader_limits()),stage='source')
        self.assertEqual(error.exception.code,'process_unavailable')
        self.assertEqual(self.version_transport.calls,before)
        # A forged version is never used to manufacture the response.
        binding=pdf.capture_execution();binding['tools']['pdfinfo']['version']='forged'
        with self.assertRaises(pdf.PdfBindingError) as error:pdf.verify_execution(binding,budget=pdf.Budget(pdf.reader_limits()))
        self.assertEqual(error.exception.code,'tool_version_mismatch')

    def test_fixed_capture_limits_and_negative_probe_mapping(self):
        self.assertEqual(pdf.CAPTURE_LIMITS,dict(wall_timeout_ms=5000,process_timeout_ms=2000,cleanup_timeout_ms=1000,max_process_output_bytes=65536,max_total_output_bytes=131072,max_binary_bytes=134217728))
        for step,code,status in [(dict(status=7),'process_failed',7),(dict(unavailable=True),'process_unavailable',None),(dict(stdout=b'x'*65537),'process_output_limit',None),(dict(delay=3),'process_timeout',None)]:
            with self.subTest(code=code),SimulatedTransport([step]) as sim:
                failures=[]
                def observed(argv,budget,**kwargs):
                    try:return REAL_RUN(argv,budget,**kwargs)
                    except pdf.PdfReadError as error:
                        failures.append((error.code,error.stage,error.physical_page,error.exit_status));raise
                with patch.object(pdf,'_run',side_effect=observed),self.assertRaises(pdf.PdfBindingError) as error:pdf.capture_execution()
                self.assertEqual(failures,[(code,'source',None,status)])
                self.assertEqual(str(error.exception),'tool_probe_failed pdfinfo')
                self.assertEqual(sim.launches,[[str((self.bin/'pdfinfo').resolve()),'-v']])
        with patch.object(pdf,'_run',side_effect=pdf.PdfCleanupError()),self.assertRaises(pdf.PdfCleanupError):pdf.capture_execution()

    def test_one_document_clock_covers_two_probes_info_and_successive_pages(self):
        binding=pdf.capture_execution();steps=[dict(delay=.03,stdout=b'synthetic 1\n') for _ in range(2)]
        steps += [dict(delay=.03,stdout=b'Pages: 3\n'),dict(delay=.03,stdout=b'one\n'),dict(delay=.03,stdout=b'two\n')]
        limits=pdf.reader_limits(dict(wall_timeout_ms=130,process_timeout_ms=100))
        with SimulatedTransport(steps) as sim:data=self.read(binding=binding,limits=limits)
        self.assertEqual(data['error'],dict(code='document_timeout',stage='page_text',physical_page=2,exit_status=None))
        self.assertEqual(data['pages'],[]);self.assertEqual(len(sim.launches),5)
        self.assertEqual([a[-1] for a in sim.launches[:2]],['-v','-v'])
        self.assertEqual(sim.launches[2],[str((self.bin/'pdfinfo').resolve()),str(self.source)])
        self.assertEqual([a[a.index('-f')+1] for a in sim.launches[3:]],['1','2'])
        self.assertEqual(sim.steps,[])

    def test_one_output_ledger_includes_probe_stderr_info_and_page(self):
        binding=pdf.capture_execution()
        steps=[dict(stdout=b'synthetic ',stderr=b'1\n') for _ in range(2)]
        steps += [dict(stdout=b'Pages: 2\n'),dict(stdout=b'page\n',stderr=b'abcd')]
        limits=pdf.reader_limits(dict(max_process_output_bytes=40,max_total_output_bytes=40,max_text_bytes=40,max_page_text_bytes=40,max_line_bytes=40))
        budgets=[];real_budget=pdf.Budget
        def observe(value):
            budget=real_budget(value);budgets.append(budget);return budget
        with SimulatedTransport(steps) as sim,patch.object(pdf,'Budget',side_effect=observe):data=self.read(binding=binding,limits=limits)
        self.assertEqual(data['error'],dict(code='document_output_limit',stage='page_text',physical_page=1,exit_status=None))
        self.assertEqual(len(budgets),1);self.assertEqual(budgets[0].total_output_bytes,42)
        self.assertEqual(len(sim.launches),4);self.assertEqual(data['pages'],[])

    def test_cleanup_extra_grant_cannot_renew_for_another_command(self):
        with SimulatedTransport([]) as sim:
            budget=pdf.Budget(pdf.reader_limits(dict(wall_timeout_ms=100,process_timeout_ms=100,cleanup_timeout_ms=20)))
            child=SimpleNamespace(pid=424242,wait=lambda timeout:0)
            with patch.object(pdf.os,'killpg',return_value=None):
                start=sim.now
                with self.assertRaises(pdf.PdfCleanupError):pdf._cleanup(child,budget)
                first=sim.now-start;self.assertTrue(budget.cleanup_granted)
                start=sim.now
                with self.assertRaises(pdf.PdfCleanupError):pdf._cleanup(child,budget)
                second=sim.now-start
            self.assertLessEqual(first,.041);self.assertLessEqual(second,.021)
            self.assertEqual(budget.deadline,.1)

    def test_capture_limits_binding_requires_exact_integer_literals(self):
        binding=pdf.capture_execution()
        with patch.object(pdf.subprocess,'Popen',side_effect=AssertionError('Pure schema validation must execute no process')):
            self.assertEqual(pdf.validate_execution_binding(binding),binding)
            self.assertTrue(all(type(v) is int for v in pdf.validate_execution_binding(binding)['capture_limits'].values()))
            for field,value in pdf.CAPTURE_LIMITS.items():
                for invalid in (float(value),str(value),True):
                    bad=copy.deepcopy(binding);bad['capture_limits'][field]=invalid
                    with self.subTest(field=field,type=type(invalid).__name__):
                        with self.assertRaises(pdf.PdfBindingError) as error:pdf.validate_execution_binding(bad)
                        self.assertEqual(error.exception.code,'binding_schema')
                bad=copy.deepcopy(binding);del bad['capture_limits'][field]
                with self.subTest(missing=field),self.assertRaises(pdf.PdfBindingError) as error:pdf.validate_execution_binding(bad)
                self.assertEqual(error.exception.code,'binding_schema')
            bad=copy.deepcopy(binding);bad['capture_limits']['extra']=1
            with self.assertRaises(pdf.PdfBindingError) as error:pdf.validate_execution_binding(bad)
            self.assertEqual(error.exception.code,'binding_schema')
            for invalid in (None,[],list(pdf.CAPTURE_LIMITS.items())):
                bad=copy.deepcopy(binding);bad['capture_limits']=invalid
                with self.subTest(container=type(invalid).__name__),self.assertRaises(pdf.PdfBindingError) as error:pdf.validate_execution_binding(bad)
                self.assertEqual(error.exception.code,'binding_schema')

    def test_binding_free_strings_reject_lone_surrogates_before_canonical_hash(self):
        binding=pdf.capture_execution()
        fields=[('interpreter',key) for key in ('absolute_path','implementation','version','cache_tag')]
        fields += [('tools',name,key) for name in pdf.TOOLS for key in ('absolute_path','version')]
        self.assertEqual(len(fields),8)
        def changed(keys,value):
            candidate=copy.deepcopy(binding);target=candidate
            for key in keys[:-1]:target=target[key]
            target[keys[-1]]=('/tmp/'+value) if keys[-1]=='absolute_path' else value
            return json.loads(json.dumps(candidate,ensure_ascii=True))
        with patch.object(pdf.subprocess,'Popen',side_effect=AssertionError('Schema Unicode checks must launch no process')):
            for keys in fields:
                for label,value in [('high','\ud800'),('low','\udfff'),('embedded','normal\ud800tail')]:
                    candidate=changed(keys,value)
                    for entry in ('validate','read'):
                        with self.subTest(field='.'.join(keys),variant=label,entry=entry):
                            try:
                                if entry=='validate':pdf.validate_execution_binding(candidate)
                                else:pdf.read_pdf(self.source,pdf.reader_options(),pdf.reader_limits(),candidate,self.pin)
                            except pdf.PdfBindingError as error:self.assertEqual(error.code,'binding_schema')
                            except UnicodeError:self.fail('UnicodeError escaped instead of stable binding_schema')
                            else:self.fail('Unencodable binding string accepted')
            for value in ('Café',json.loads('"\\ud83d\\ude00"')):
                for keys in fields:
                    candidate=changed(keys,value)
                    with self.subTest(positive='.'.join(keys),value=value):
                        self.assertEqual(pdf.validate_execution_binding(candidate),candidate)
                        self.assertTrue(json.dumps(candidate,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8'))


if __name__=='__main__':unittest.main()
