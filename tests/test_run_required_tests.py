"""Required integration selections must execute tests and never pass with skips."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / 'tools/run_required_tests.py'


class RequiredRunnerTests(unittest.TestCase):
    def invoke(self, source, *names):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, 'runner_fixture.py').write_text(source)
            env = os.environ.copy()
            env['PYTHONPATH'] = directory
            return subprocess.run([sys.executable, '-S', str(RUNNER), *names],
                                  cwd=directory, env=env, capture_output=True, text=True, timeout=30)

    def test_success_runs_from_outside_repository(self):
        result = self.invoke('import unittest\nclass Example(unittest.TestCase):\n def test_ok(self): pass\n', 'runner_fixture')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('Ran 1 test', result.stderr)

    def test_real_skip_fails_with_identity_and_reason(self):
        result = self.invoke('import unittest\nclass Example(unittest.TestCase):\n @unittest.skip("missing actual tool")\n def test_tool(self): pass\n', 'runner_fixture')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('runner_fixture.Example.test_tool', result.stderr)
        self.assertIn('missing actual tool', result.stderr)
        self.assertIn('required', result.stderr.lower())

    def test_real_failure_fails(self):
        result = self.invoke('import unittest\nclass Example(unittest.TestCase):\n def test_bad(self): self.fail("real assertion failed")\n', 'runner_fixture')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('real assertion failed', result.stderr)

    def test_zero_tests_fails(self):
        result = self.invoke('', 'runner_fixture')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('no tests', result.stderr.lower())

    def test_empty_selection_fails_cli(self):
        result = self.invoke('')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('usage:', result.stderr)

    def test_loader_error_fails(self):
        result = self.invoke('', 'absent_required_suite')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('absent_required_suite', result.stderr)

    def test_empty_module_cannot_hide_beside_success(self):
        result = self.invoke('', 'test_pdf_tables.PdfTableTests.test_strict_json', 'runner_fixture')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('no tests', result.stderr.lower())

    def test_cli_resolves_repository_and_tests_explicitly(self):
        result = self.invoke('', 'test_pdf_tables.PdfTableTests.test_strict_json')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('Ran 1 test', result.stderr)


if __name__ == '__main__':
    unittest.main()
