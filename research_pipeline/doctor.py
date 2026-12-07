"""Read-only, capability-oriented runtime inventory; never install or configure tools."""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import selectors
import shutil
import signal
import subprocess
import sys
import time

SCHEMA = 'portable-runtime-doctor@1'


def _probe(argv, timeout=5, max_output=16384):
    """Run trusted probe argv with bounded time and captured bytes, without a shell."""
    executable = shutil.which(str(argv[0]))
    if not executable:
        return dict(status='missing', path=str(argv[0]), reason='Executable not found')
    output = bytearray(); process = None; reason = None
    try:
        process = subprocess.Popen([executable]+list(argv[1:]), stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                   start_new_session=(os.name == 'posix'))
        deadline = time.monotonic()+timeout
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            while selector.get_map():
                remaining = deadline-time.monotonic()
                if remaining <= 0:
                    reason = 'Probe timed out'; break
                ready = selector.select(min(remaining, .1))
                for key, _ in ready:
                    chunk = os.read(key.fd, min(4096, max_output-len(output)+1))
                    if not chunk:
                        selector.unregister(key.fileobj); continue
                    output.extend(chunk)
                    if len(output) > max_output:
                        del output[max_output:]; reason = 'Probe output limit exceeded'; break
                if reason: break
            if reason is None:
                try: process.wait(timeout=max(.001, deadline-time.monotonic()))
                except subprocess.TimeoutExpired: reason = 'Probe timed out'
        if reason is None and process.returncode != 0:
            reason = 'Probe exited with status '+str(process.returncode)
    except (OSError, ValueError) as exc:
        reason = 'Probe unavailable: '+str(exc)
    finally:
        if process is not None:
            if process.poll() is None or reason:
                try:
                    if os.name == 'posix': os.killpg(process.pid, signal.SIGKILL)
                    else: process.kill()
                except ProcessLookupError: pass
            process.wait()
            process.stdout.close()
    text = bytes(output).decode('utf-8', errors='replace')
    # Decoding malformed UTF-8 must not expand the retained byte budget.
    text = text.encode('utf-8')[:max_output].decode('utf-8', errors='ignore').strip()
    result = dict(status='unknown' if reason else 'available', path=executable, output=text)
    if reason: result['reason'] = reason
    return result


def _rscript(explicit):
    if explicit is not None: return str(explicit)
    if os.environ.get('ECOLOGY_META_RSCRIPT'): return os.environ['ECOLOGY_META_RSCRIPT']
    if Path('/usr/local/bin/Rscript').is_file(): return '/usr/local/bin/Rscript'
    return shutil.which('Rscript') or 'Rscript'


def _capability(tools, names, posix=False):
    states = [tools[name]['status'] for name in names]
    status = 'missing' if 'missing' in states else 'unknown' if 'unknown' in states else 'available'
    result=dict(status=status, tools=names)
    if posix:
        result['requires_posix']=True
        if os.name!='posix' or sys.platform=='win32':result.update(status='missing',reason='This pipeline requires a POSIX runtime')
    return result


def report(rscript=None, r_library=None, node=None, modules=None, independent_reader=None):
    """Inspect executable/package availability; no proof of scientific or host readiness."""
    if independent_reader is not None and type(independent_reader) is not bool:
        raise ValueError('independent_reader must be a host-declared boolean or None')
    tools = {name:_probe([name, '-v' if name.startswith('pdf') else '--version'])
             for name in ['pdftotext','pdfinfo','pdftohtml','pdftoppm','tesseract']}
    try: pillow = dict(status='available', version=importlib.metadata.version('Pillow'))
    except importlib.metadata.PackageNotFoundError:
        pillow = dict(status='missing', reason='Optional Pillow distribution not found')
    r_binary = _probe([_rscript(rscript), '--version'])
    library = r_library if r_library is not None else os.environ.get('ECOLOGY_META_R_LIBRARY')
    packages = dict(status='unknown', library=None, reason='No project R library selected')
    if library is not None:
        library = str(Path(library).absolute())
        packages = dict(status='missing', library=library, reason='Selected project R library does not exist')
        if Path(library).is_dir():
            packages = dict(status='unknown', library=library, reason='R binary is not available')
            if r_binary['status'] == 'available':
                script = ('lib <- commandArgs(TRUE)[1]; '
                          'for (p in c("metafor","jsonlite")) { '
                          'f <- find.package(p, lib.loc=lib, quiet=TRUE); '
                          'if (!length(f)) cat(p,"MISSING","",sep="\\t") '
                          'else cat(p,as.character(packageVersion(p,lib.loc=lib)),normalizePath(f),sep="\\t"); '
                          'cat("\\n") }')
                probe = _probe([r_binary['path'], '--vanilla', '-e', script, library])
                packages = dict(status=probe['status'], library=library, versions={}, paths={})
                if probe['status'] == 'available':
                    for line in probe['output'].splitlines():
                        fields=line.split('\t')
                        if len(fields) >= 2 and fields[0] in ['metafor','jsonlite']:
                            packages['versions'][fields[0]] = None if fields[1]=='MISSING' else fields[1]
                            packages['paths'][fields[0]] = fields[2] if len(fields)>2 and fields[2] else None
                    if set(packages['versions']) != {'metafor','jsonlite'}:
                        packages.update(status='unknown', reason='R package probe returned incomplete results')
                    elif None in packages['versions'].values():
                        packages.update(status='missing', reason='Required package absent from selected project library')
                else: packages['reason'] = probe.get('reason','R package probe failed')
    configured_node = node if node is not None else os.environ.get('ECOLOGY_XLSX_NODE')
    configured_modules = modules if modules is not None else os.environ.get('ECOLOGY_XLSX_MODULES')
    artifact = dict(status='unknown', reason='Optional Node/artifact-tool runtime not configured')
    if configured_node is not None or configured_modules is not None:
        artifact = dict(status='missing', reason='Both Node and artifact-tool module paths are required')
        if configured_node and configured_modules:
            runtime = _probe([str(configured_node), '--version'])
            package = Path(configured_modules)/'@oai/artifact-tool/package.json'
            artifact = dict(status=runtime['status'], node=runtime, modules=str(configured_modules), basis='version_inventory', rendered=False)
            if not package.is_file(): artifact.update(status='missing', reason='artifact-tool package not found')
            else:
                try: artifact['version'] = json.loads(package.read_text())['version']
                except (OSError, ValueError, KeyError, TypeError): artifact.update(status='unknown', reason='Cannot read artifact-tool package version')
    host = dict(status='unknown', basis='not_declared', reason='CLI cannot test host independent-reader dispatch')
    if independent_reader is not None:
        host = dict(status='available' if independent_reader else 'missing', basis='host_declared', tested=False)
    capabilities = dict(pdf_text=_capability(tools,['pdftotext','pdfinfo']),
                        native_pdf=_capability(tools,['pdftohtml','pdftoppm','pdfinfo'],posix=True),
                        ocr=_capability(tools,['pdftoppm','tesseract'],posix=True), basic_xlsx=dict(status='available', backend='stdlib', value_only=True),
                        pillow=pillow, artifact_xlsx=artifact,
                        r_analysis=dict(status='missing' if 'missing' in [r_binary['status'],packages['status']] else 'available' if r_binary['status']==packages['status']=='available' else 'unknown'))
    return dict(schema_version=SCHEMA, python=dict(path=sys.executable, version=sys.version.split()[0],
                minimum='3.9', status='available' if sys.version_info >= (3,9) else 'missing'),
                tools=tools, r=dict(binary=r_binary, packages=packages), capabilities=capabilities,
                host_independent_reader=host, scientific_readiness_assessed=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json',action='store_true');parser.add_argument('--rscript');parser.add_argument('--r-library')
    parser.add_argument('--node');parser.add_argument('--modules');parser.add_argument('--independent-reader', choices=['available','missing'])
    args=parser.parse_args();host=None if args.independent_reader is None else args.independent_reader=='available'
    result=report(args.rscript,args.r_library,args.node,args.modules,host)
    if args.json: print(json.dumps(result,ensure_ascii=False,indent=2))
    else:
        print('Portable runtime capabilities (read-only; scientific readiness not assessed)')
        print('Python: '+result['python']['version']+' '+result['python']['path'])
        for name,cap in result['capabilities'].items():print(name+': '+cap['status'])
        for name,probe in result['tools'].items():
            print(name+': '+probe['status']+' '+probe.get('path','')+' '+probe.get('output','').split('\n')[0])
        print('R: '+result['r']['binary'].get('path','unknown')+' '+result['r']['binary'].get('output','').split('\n')[0])
        print('R project library: '+str(result['r']['packages']['library']))
        for package in ['metafor','jsonlite']:
            packages=result['r']['packages']
            print(package+': '+str(packages.get('versions',{}).get(package,'unknown'))+' '+str(packages.get('paths',{}).get(package,'unknown')))
        print('Host independent reader: '+result['host_independent_reader']['status']+' ('+result['host_independent_reader']['basis']+')')


if __name__ == '__main__': main()
