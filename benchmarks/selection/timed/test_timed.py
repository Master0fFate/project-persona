"""Check the timer, archived submission integrity and paired arithmetic."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from chart import points
from verify import elapsed, summarize


class Timer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copy(Path(__file__).with_name('clock.py'), self.root)
        for name in ('assignment.txt', 'brief.md', 'subject.py'):
            (self.root / name).write_text(name, encoding='utf-8')
        for name in ('first.json', 'review.json'):
            (self.root / name).write_text(json.dumps(list(range(10))))

    def clock(self, cmd, ok=True):
        p = subprocess.run([sys.executable, 'clock.py', cmd], cwd=self.root, capture_output=True)
        self.assertEqual(p.returncode == 0, ok, p.stderr)

    def test_receipt_sequence(self):
        self.clock('start')
        self.clock('start', False)
        self.clock('review', False)
        self.clock('first')
        self.clock('elapsed')
        self.clock('first', False)
        self.clock('review')
        self.clock('review', False)
        times = elapsed(self.root)
        self.assertGreater(times['review'], times['first'])
        (self.root / 'first.json').write_text('[]')
        with self.assertRaisesRegex(ValueError, 'Changed submission'):
            elapsed(self.root)

    def test_review_cannot_reset_clock(self):
        for command in ('start', 'first', 'review'):
            self.clock(command)
        receipt = self.root / 'review-receipt.json'
        data = json.loads(receipt.read_text())
        data['start_ns'] += 1
        receipt.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, 'Inconsistent clock'):
            elapsed(self.root)

    def test_score_all_results(self):
        def entry(seconds, caught):
            return dict(elapsed_ns=seconds * 10**9, caught=caught, score=len(caught))

        rows = [dict(faults=4, standard=entry(3, [0, 1]), persona=entry(4, [1, 2])),
                dict(faults=6, standard=entry(7, [0]), persona=entry(4, [0, 1]))]
        self.assertEqual(points(rows, 'standard'), [(0, 0), (3, 2), (10, 3)])
        self.assertEqual(points(rows, 'persona'), [(0, 0), (4, 2), (8, 4)])
        data = summarize(rows, 10)
        self.assertEqual(data['paired'], dict(both=2, standard_only=1, persona_only=2, neither=5))
        self.assertEqual(data['difference_points'], 10)
        self.assertEqual(data['less_time_percent'], 20)
        self.assertTrue(data['time_target'] and data['detection_target'])
        rows[0]['standard'] = dict(entry(3, []), error='invalid')
        self.assertIsNone(summarize(rows, 10)['less_time_percent'])


if __name__ == '__main__':
    unittest.main()
