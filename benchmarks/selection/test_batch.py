"""Contract checks for the batch entry point."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[2] / 'skills/project-persona/scripts'


class Batch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for key in ('one', 'two'):
            folder = self.root / key
            folder.mkdir()
            (folder/'subject.py').write_text('def evaluate(x): return x >= 5\n')
            (folder/'pool.json').write_text(json.dumps(list(range(10))))
        (self.root/'one'/'keep.json').write_text('[9]')

    def batch(self, *args, valid=True):
        result = subprocess.run([sys.executable, '-B', str(SCRIPTS/'batch.py'), str(self.root),
                                 '--budget', '2', '--quick', *args], capture_output=True, text=True,
                                timeout=20)
        self.assertEqual(result.returncode == 0, valid, result.stderr)
        if not valid:
            self.assertEqual(result.stdout, '')
            return result.stderr
        return json.loads(result.stdout)

    def test_isolation(self):
        result = self.batch()
        self.assertEqual(result, self.batch('--jobs', '1'))
        self.assertEqual(set(result), {'one', 'two'})
        self.assertEqual(result['one'], [9, 5])
        self.assertEqual(len(result['two']), 2)
        self.assertIn(5, result['two'])

    def test_no_partial_output(self):
        (self.root/'two'/'keep.json').write_text('[true]')
        self.assertIn('keep.json', self.batch(valid=False))
        (self.root/'two'/'keep.json').write_text('[20]')
        self.assertIn('two', self.batch(valid=False))
        (self.root/'two'/'pool.json').unlink()
        self.assertIn('pool.json', self.batch(valid=False))

    def test_risks_require_opt_in(self):
        (self.root/'one'/'risks.json').write_text('invalid')
        self.assertEqual(self.batch()['one'], [9, 5])
        self.assertIn('one', self.batch('--risks', valid=False))
