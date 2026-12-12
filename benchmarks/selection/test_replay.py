"""Contract checks for the installed selector and generated test suites."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[2] / "skills/project-persona/scripts/replay.py"
SOURCE = """def calculate(c):
    if c['void']:
        return 'void'
    units = c['units']
    base = units * 3
    if units >= 10:
        return min(base - 2, 50)
    return base
"""


class RegressionTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / 'tickets.py'
        self.source.write_text(SOURCE, encoding='utf-8')
        self.rows = [{'units': x, 'void': v} for x in range(1, 30) for v in (False, True)]
        self.pool = self.root / 'pool.json'
        self.pool.write_text(json.dumps(self.rows), encoding='utf-8')
        self.plan = self.root / 'picks.json'

    def command(self, *args, valid=True):
        proc = subprocess.run([sys.executable, '-B', *args], cwd=self.root, timeout=15,
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode == 0, valid, proc.stdout + proc.stderr)
        return proc

    def choose(self, *args, **kwargs):
        return self.command(TOOL, self.source, self.pool, '--function', 'calculate',
                            '--budget', '5', *args, **kwargs)

    def test_executable_suite(self):
        proc = self.choose('--keep', '0')
        ids = json.loads(proc.stdout)
        self.assertEqual(len(set(ids)), 5)
        self.assertIn(0, ids)
        self.assertIn(18, ids)  # 10 units, valid order.
        self.assertEqual(proc.stdout, self.choose('--keep', '0').stdout)
        self.plan.write_text(proc.stdout, encoding='utf-8')
        self.assertEqual(self.choose('--audit', self.plan).stdout, '')
        tests = self.choose('--audit', self.plan, '--approved-tests')
        suite = self.root / 'test_tickets.py'
        suite.write_text(tests.stdout, encoding='utf-8')
        self.command(suite)
        self.source.write_text(SOURCE.replace('>=', '>'), encoding='utf-8')
        self.assertIn('index=18', self.command(suite, valid=False).stderr)
        self.source.write_text(SOURCE, encoding='utf-8')
        self.command(suite)

    def test_quick_selection_and_review(self):
        # Distinguish the exact boundary, a required incident and a custom risk.
        risks = self.root / 'risk.json'
        risks.write_text(json.dumps([['return base', 'return 0 if units == 7 else base']]))
        args = ('--quick', '--keep', '1', '--risks', risks)
        chosen = self.choose(*args)
        self.plan.write_text(chosen.stdout)
        ids = json.loads(chosen.stdout)
        self.assertEqual(len(set(ids)), 5)
        self.assertTrue({1, 12, 18} <= set(ids))
        self.assertEqual(self.choose(*args, '--audit', self.plan).stdout, '')
        suite = self.root / 'fast_checks.py'
        suite.write_text(self.choose(*args, '--audit', self.plan, '--approved-tests').stdout)
        self.command(suite)
        self.source.write_text(SOURCE.replace('return base', 'return 0 if units == 7 else base'))
        self.assertIn('index=12', self.command(suite, valid=False).stderr)
        self.source.write_text(SOURCE)
        self.command(suite)

    def test_balanced_mode(self):
        chosen = self.choose('--balanced', '--keep', '1')
        self.assertEqual(chosen.stdout, self.choose('--balanced', '--keep', '1').stdout)
        self.assertTrue({1, 18} <= set(json.loads(chosen.stdout)))
        self.plan.write_text(chosen.stdout)
        self.assertEqual(self.choose('--balanced', '--audit', self.plan).stdout, '')
        self.choose('--quick', '--balanced', valid=False)

    def test_invalid_plans(self):
        for ids in ([0], [1, 1, 2, 3, 4], [1, 2, 3, 4, 999], [True, 2, 3, 4, 5]):
            self.plan.write_text(json.dumps(ids), encoding='utf-8')
            self.choose('--audit', self.plan, valid=False)
        self.plan.write_text('[1, 2, 3, 4, 5]', encoding='utf-8')
        self.choose('--audit', self.plan, '--keep', '0', valid=False)
        self.choose('--keep', '0', '0', valid=False)
        self.choose('--keep', '-1', valid=False)
        self.pool.write_text(json.dumps(self.rows + self.rows), encoding='utf-8')
        self.choose(valid=False)

    def test_reviewed_risks(self):
        path = self.root / 'proposals.json'
        path.write_text(json.dumps([['return base', 'return base - 1 if units == 7 else base']]))
        picks = self.choose('--risks', path)
        self.assertIn(12, json.loads(picks.stdout))
        self.assertIn("Priority score", picks.stderr)
        path.write_text(json.dumps([['base', 'total']]))
        self.assertIn('exactly one', self.choose('--risks', path, valid=False).stderr)
        path.write_text(json.dumps([['return base', 'return (']]))
        self.assertIn('compile', self.choose('--risks', path, valid=False).stderr)

    def test_bad_controls(self):
        self.source.write_text("def calculate(c): return c.pop('units')\n", encoding='utf-8')
        self.assertIn('modified', self.choose(valid=False).stderr)
        self.source.write_text("n=0\ndef calculate(c):\n    global n\n    n+=1\n    return n\n", encoding='utf-8')
        self.assertIn('order-dependent', self.choose(valid=False).stderr)

    def test_path_fallback(self):
        self.source.write_text("def calculate(c): return c\n", encoding='utf-8')
        proc = self.choose('--keep', '5', '7', '42', '3', '4')
        self.assertIn('paths only', proc.stderr)
        self.assertEqual(json.loads(proc.stdout), [5, 7, 42, 3, 4])


if __name__ == '__main__':
    unittest.main()
