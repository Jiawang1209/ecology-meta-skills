"""Capability probes are read-only; fake binaries only model process boundaries."""
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


class DoctorTests(unittest.TestCase):
    def api(self):
        return importlib.import_module('research_pipeline.doctor')

    def test_absent_tools_are_missing_but_undeclared_host_and_library_unknown(self):
        with patch.dict(os.environ, {'PATH': ''}, clear=True):
            report = self.api().report(rscript='/missing/Rscript')
        self.assertEqual(report['schema_version'], 'portable-runtime-doctor@1')
        self.assertEqual(report['capabilities']['pdf_text']['status'], 'missing')
        self.assertEqual(report['host_independent_reader']['status'], 'unknown')
        self.assertEqual(report['r']['packages']['status'], 'unknown')
        self.assertEqual(report['capabilities']['basic_xlsx']['status'], 'available')
        self.assertFalse(report['scientific_readiness_assessed'])

    def test_r_argument_environment_and_intended_binary_precedence(self):
        api = self.api()
        with patch.dict(os.environ, {'ECOLOGY_META_RSCRIPT': '/env/Rscript'}, clear=True):
            self.assertEqual(api._rscript('/argument/Rscript'), '/argument/Rscript')
            self.assertEqual(api._rscript(None), '/env/Rscript')
        with patch.dict(os.environ, {'PATH': '/miniforge/bin'}, clear=True), patch.object(Path, 'is_file', return_value=True):
            self.assertEqual(api._rscript(None), '/usr/local/bin/Rscript')

    def test_probe_bounds_output_timeout_and_nonzero_as_unknown(self):
        api = self.api()
        for code in ["print('x'*100000)", 'import time;time.sleep(5)', 'raise SystemExit(2)']:
            result = api._probe([sys.executable, '-c', code], timeout=.1, max_output=1024)
            self.assertEqual(result['status'], 'unknown')
            self.assertLessEqual(len(result.get('output', '').encode()), 1024)
        self.assertEqual(api._probe(['/missing/tool'])['status'], 'missing')

    def test_available_tools_and_project_packages_versions_without_mutations(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);lib=root/'project-library';lib.mkdir()
            binary=root/'Rscript'
            binary.write_text('#!'+sys.executable+'\nimport sys\nprint("Rscript 4.5.1" if "--version" in sys.argv else "metafor\\t4.8-0\\njsonlite\\t2.0.0")\n')
            binary.chmod(0o755)
            before={p.relative_to(root):p.read_bytes() if p.is_file() else None for p in root.rglob('*')}
            report=self.api().report(rscript=str(binary), r_library=str(lib), independent_reader=True)
            after={p.relative_to(root):p.read_bytes() if p.is_file() else None for p in root.rglob('*')}
            self.assertEqual(before, after)
            self.assertEqual(report['r']['packages']['versions'], {'metafor':'4.8-0','jsonlite':'2.0.0'})
            self.assertEqual(report['host_independent_reader']['basis'], 'host_declared')
            self.assertEqual(report['r']['packages']['library'],str(lib))

    def test_cli_json_succeeds_even_when_optional_capabilities_missing(self):
        result=subprocess.run([sys.executable,'-B','-S','-m','research_pipeline.doctor','--json','--rscript','/missing/Rscript'],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)['r']['binary']['status'],'missing')

    def test_package_missing_and_failed_probe_remain_distinct(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);library=root/'lib';library.mkdir();binary=root/'Rscript'
            binary.write_text('#!'+sys.executable+'\nimport sys\nprint("R 4.5.1" if "--version" in sys.argv else "metafor\\tMISSING\\t\\njsonlite\\t2.0.0\\t/project/lib/jsonlite")\n');binary.chmod(0o755)
            report=self.api().report(rscript=binary,r_library=library)
            self.assertEqual(report['r']['packages']['status'],'missing')
            self.assertEqual(report['r']['packages']['paths']['jsonlite'],'/project/lib/jsonlite')
            binary.write_text('#!'+sys.executable+'\nimport sys\nprint("R 4.5.1")\nsys.exit(0 if "--version" in sys.argv else 3)\n')
            self.assertEqual(self.api().report(rscript=binary,r_library=library)['r']['packages']['status'],'unknown')

    def test_text_cli_names_detected_tool_paths_and_versions(self):
        result=subprocess.run([sys.executable,'-B','-S','-m','research_pipeline.doctor','--rscript','/missing/Rscript'],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('pdftotext:',result.stdout)
        self.assertIn('metafor:',result.stdout)
        self.assertIn('not assessed',result.stdout)

    def test_invalid_optional_package_metadata_reports_unknown(self):
        with tempfile.TemporaryDirectory() as folder:
            modules=Path(folder);package=modules/'@oai/artifact-tool/package.json';package.parent.mkdir(parents=True)
            for content in ['[]','null','{"name":"missing-version"}','not-json']:
                package.write_text(content)
                with self.subTest(content=content):
                    result=self.api().report(rscript='/missing/Rscript',node=sys.executable,modules=modules)
                    self.assertEqual(result['capabilities']['artifact_xlsx']['status'],'unknown')

    def test_ocr_requires_pdftoppm_even_when_tesseract_exists(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for tool in ['pdftotext','pdfinfo','pdftohtml','tesseract']:
                binary=root/tool;binary.write_text('#!'+sys.executable+'\nprint("controlled probe 1.0")\n');binary.chmod(0o755)
            with patch.dict(os.environ,{'PATH':str(root)},clear=True):
                result=self.api().report(rscript='/missing/Rscript')
            self.assertEqual(result['tools']['tesseract']['status'],'available')
            self.assertEqual(result['capabilities']['ocr']['status'],'missing')
            self.assertIn('pdftoppm',result['capabilities']['ocr']['tools'])

    def test_native_pdf_and_ocr_report_missing_posix_platform(self):
        with patch('sys.platform','win32'):
            result=self.api().report(rscript='/missing/Rscript')
        self.assertEqual(result['capabilities']['native_pdf']['status'],'missing')
        self.assertEqual(result['capabilities']['ocr']['status'],'missing')
        self.assertIn('POSIX',result['capabilities']['native_pdf']['reason'])

    def test_actual_optional_r_reads_selected_existing_library_versions(self):
        rscript=Path('/usr/local/bin/Rscript')
        library=Path('/Library/Frameworks/R.framework/Versions/4.6/Resources/library')
        if not rscript.is_file() or not (library/'jsonlite/DESCRIPTION').is_file():
            self.skipTest('Optional actual R/jsonlite inventory fixture unavailable')
        expected={}
        for line in (library/'jsonlite/DESCRIPTION').read_text().splitlines():
            if line.startswith('Version:'):expected['version']=line.split(':',1)[1].strip()
        result=self.api().report(rscript=rscript,r_library=library)['r']['packages']
        self.assertEqual(result['versions']['jsonlite'],expected['version'])
        self.assertEqual(Path(result['paths']['jsonlite']).resolve(),(library/'jsonlite').resolve())
        if not (library/'metafor').is_dir():
            self.assertEqual(result['status'],'missing')
            self.assertIsNone(result['versions']['metafor'])
