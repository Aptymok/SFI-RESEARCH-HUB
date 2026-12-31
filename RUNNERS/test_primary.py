"""Gate tests: no fabricated participant records or independent adjudication."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent

def call(*args):
    run = subprocess.run([sys.executable, str(HERE / 'primary.py'), *args],
                         capture_output=True, text=True, check=False)
    return run.returncode, json.loads(run.stdout)

class PrimaryGateTests(unittest.TestCase):
    def test_both_confirmatory_runs_refuse_missing_frozen_evidence(self):
        for track in ('a-ai', 'b-emp-001'):
            with self.subTest(track=track):
                rc, evidence = call(track, '--mode', 'confirmatory')
                self.assertEqual(rc, 2)
                self.assertEqual(evidence['status'], 'BLOCKED')
                self.assertFalse(evidence['confirmatory'])
                self.assertIsNone(evidence['hypothesis_decision'])
                self.assertTrue(evidence['missing_confirmatory_evidence'])

    def test_a_ai_does_not_turn_scaffold_into_descriptive_data(self):
        rc, evidence = call('a-ai', '--mode', 'descriptive')
        self.assertEqual(rc, 2)
        self.assertIsNone(evidence['hypothesis_decision'])

    def test_b_missing_archive_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            rc, evidence = call('b-emp-001', '--mode', 'descriptive', '--archive',
                                str(Path(directory) / 'missing.zip'))
            self.assertEqual(rc, 2)
            self.assertIn('missing', evidence['error'])
            self.assertFalse(evidence['confirmatory'])
            self.assertIn('10.17632/ng33vg479n.1', evidence['source']['doi'])

    def test_b_wrong_file_refused_even_at_expected_size(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'invalid.zip'
            path.write_bytes(b'\x00' * 360049)
            rc, evidence = call('b-emp-001', '--mode', 'descriptive', '--archive', str(path))
            self.assertEqual(rc, 2)
            self.assertIn('SHA-256', evidence['error'])
            self.assertFalse(evidence['confirmatory'])

if __name__ == '__main__':
    unittest.main()
