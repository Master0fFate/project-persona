"""Integrity checks for the timed batch results."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from release import jobs, NAMES, submission


class Receipts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = {name: list(range(10)) for name in NAMES}
        self.record(json.dumps(self.data))

    def record(self, raw, start=10, end=50):
        (self.root / 'selection.json').write_bytes(raw.encode())
        receipt = dict(start_ns=start, end_ns=end, sha256=sha256(raw.encode()).hexdigest())
        (self.root / 'receipt.json').write_text(json.dumps(receipt))

    def test_hash_and_clock(self):
        self.assertEqual(submission(self.root), (40, self.data))
        (self.root / 'selection.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'Hash mismatch'):
            submission(self.root)
        for start in (False, 50, 100):
            self.record(json.dumps(self.data), start=start)
            with self.assertRaisesRegex(ValueError, 'Invalid clock'):
                submission(self.root)

    def test_missing_and_duplicate_program(self):
        self.record('{"booking": [], ' + json.dumps(self.data)[1:])
        self.assertEqual(submission(self.root), (40, {}))
        self.data.pop('booking')
        self.record(json.dumps(self.data))
        self.assertEqual(submission(self.root), (40, {}))

    def test_pairing(self):
        self.assertEqual(list(jobs()), [
            ('r11', 1, 'standard'), ('r12', 1, 'persona'),
            ('r21', 2, 'persona'), ('r22', 2, 'standard'),
            ('r31', 3, 'standard'), ('r32', 3, 'persona'),
        ])
