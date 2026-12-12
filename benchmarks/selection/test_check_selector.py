"""Check that changing the pool order preserves the meaning of each input."""
import sys
import unittest

from check_selector import measure


class OrderCheck(unittest.TestCase):
    def test_positions_follow_the_input(self):
        source = b'def evaluate(row): return row["n"]\n'
        pool = [dict(n=i) for i in range(40)]
        faults = {'inside': {3, 5}, 'outside': {17, 18}, 'last': {9}}
        command = [sys.executable, '-c', '''
import json
from pathlib import Path
pool = json.loads(Path('pool.json').read_text())
print(json.dumps([i for i, row in enumerate(pool) if row['n'] < 10]))
''']
        for seed in (None, 0, 1):
            elapsed, result = measure(command, source, pool, faults, seed)
            self.assertGreater(elapsed, 0)
            self.assertEqual(result['caught'], ['inside', 'last'])
            if seed is not None:
                self.assertNotEqual(result['indices'], list(range(10)))
        self.assertEqual([row['n'] for row in pool], list(range(40)))

    def test_invalid_is_still_invalid(self):
        with self.assertRaisesRegex(ValueError, 'duplicate index'):
            measure([sys.executable, '-c', 'print([1] * 10)'], b'', list(range(20)), {}, 0)
