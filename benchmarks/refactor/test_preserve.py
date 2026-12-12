"""Contract checks for the snapshot builder. Use Python 3.10+."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[2] / 'skills/project-persona/scripts/preserve.py'


class PreserveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.module = self.root / 'tickets.py'
        self.module.write_text("""def evaluate(c):
    if c['void']:
        return 'void'
    units = c['units']
    base = units * 3
    if units >= 10:
        return min(base - 2, 50)
    return base
""")
        self.domain = self.root / 'domain.json'
        self.domain.write_text('{"units":{"min":1,"max":1000},"void":[true,false]}')

    def make(self, *args, valid=True, approved=True):
        cmd = [sys.executable, '-B', TOOL, self.module, self.domain, *args]
        if approved:
            cmd.append('--approved')
        p = subprocess.run(cmd, capture_output=True, timeout=30)
        self.assertEqual(p.returncode == 0, valid, p.stderr)
        if not valid:
            self.assertFalse(p.stdout)
        return p.stdout

    def test_examples(self):
        rows = self.make('--count', '8')
        self.assertEqual(self.make('--count', '8'), rows)
        data = json.loads(rows)
        self.assertEqual(len(data), 8)
        self.assertIn([{"units":10,"void":False}, 28], data)
        self.assertIn([{"units":9,"void":False}, 27], data)

    def test_space_and_seeds(self):
        first = self.root / 'known.json'
        first.write_text('[{"units":7,"void":false}]')
        result = self.make('--keep', first, '--max-bytes', '210', '--samples', '60')
        self.assertLessEqual(len(result), 210)
        self.assertEqual(json.loads(result)[0], [{"units":7,"void":False},21])
        first.write_text('[{"units":0,"void":true}]')
        self.make('--keep', first, valid=False)
        self.make('--max-bytes', '12', valid=False)

    def test_reject_unsafe_assumptions(self):
        self.make(valid=False, approved=False)
        self.domain.write_text('{"units": {"min":10,"max":9}}')
        self.make(valid=False)
        self.domain.write_text('{"units":[1,1]}')
        self.make(valid=False)
        self.domain.write_text('{"units":[1,2],"void":[false,true]}')
        self.module.write_text("def evaluate(c): return c.pop('units')")
        self.make(valid=False)


if __name__ == '__main__':
    unittest.main()
