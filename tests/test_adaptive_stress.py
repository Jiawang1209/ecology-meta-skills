"""Synthetic host drives real coordinator/typed artifacts; no actual model claim."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


class AdaptiveStressTests(unittest.TestCase):
    def driver(self):
        path=ROOT/'benchmarks/adaptive_stress.py'
        self.assertTrue(path.is_file(),'Synthetic adaptive project driver is not implemented')
        spec=importlib.util.spec_from_file_location('adaptive_stress_driver',path)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        return module

    def test_real_typed_pipeline_and_dispute_are_labelled_simulation(self):
        with tempfile.TemporaryDirectory() as temporary:
            result=self.driver().run(Path(temporary)/'run',papers=2,capacity=4,dispute_every=2)
            self.assertEqual(result['papers'],2)
            self.assertEqual(result['completed_papers'],2)
            self.assertEqual(result['base_reading_tasks'],4)
            self.assertEqual(result['adjudication_tasks'],1)
            self.assertEqual(result['observed_invocations'],5)
            self.assertEqual(result['execution_mode'],'simulation')
            self.assertFalse(result['human_reviewed'])
            self.assertFalse(result['analysis_ready'])
            self.assertLessEqual(result['peak_reserved_or_running'],4)

    def test_unknown_science_finishes_without_fake_completion(self):
        with tempfile.TemporaryDirectory() as temporary:
            result=self.driver().run(Path(temporary)/'run',papers=1,capacity=1,unknown_every=1)
            self.assertEqual(result['completed_papers'],1)
            self.assertEqual(result['scientifically_unresolved_papers'],1)
            self.assertEqual(result['adjudication_tasks'],0)


if __name__=='__main__':
    unittest.main()
