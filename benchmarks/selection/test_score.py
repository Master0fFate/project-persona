"""Smoke tests. All fixtures and submissions are synthetic."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

if __package__:
    from . import score
else:
    import score


class Trial(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.folder = self.root / "cases" / "returns"
        self.folder.mkdir(parents=True)
        self.faults = []
        self.subject = "def evaluate(case):\n    x = case['x']\n"
        for i in range(24):
            line = f"    if x == {i}: return {i}"
            self.subject += line + "\n"
            self.faults.append(dict(id=f"f{i}", description=f"change {i}", old=line,
                                    new=f"    if x == {i}: return -1"))
        (self.folder / "subject.py").write_text(self.subject)
        (self.folder / "pool.py").write_text("def cases(): return [{'x': i} for i in range(24)]")
        self.save_faults()

    def save_faults(self):
        (self.folder / "faults.json").write_text(json.dumps(self.faults))

    def test_cli(self):
        script = shutil.copy(score.__file__, self.root)
        for task in score.TASKS[1:]:
            shutil.copytree(self.folder, self.folder.parent / task)
        cmd = [sys.executable, script]
        subprocess.run(cmd + ["--check"], check=True, capture_output=True)
        result = self.root / "results.json"
        self.assertFalse(result.exists())
        folder = self.root / "submissions" / "standard" / "1"
        folder.mkdir(parents=True)
        (folder / "returns.json").write_text(json.dumps(list(range(10))))
        (folder / "queue.json").write_text("[]")
        log = subprocess.check_output(cmd, text=True)
        self.assertIn("standard/1/queue: 0/24 INVALID", log)
        data = json.loads(result.read_text())
        self.assertEqual(data["aggregate"]["standard"]["score"], 10)
        self.assertEqual(data["aggregate"]["persona"]["invalid"], 8)
        entry = data["runs"]["standard"]["1"]["tasks"]["returns"]
        self.assertEqual(entry["caught"], [f"f{i}" for i in range(10)])
        self.assertEqual(data["tasks"]["returns"]["faults"][7]["first_witness"], 7)

    def test_bad_entries(self):
        path = self.root / "entry.json"
        for bad in [False, 1.0, "0", -1, 24, 9, None, [], {}]:
            path.write_text(json.dumps([bad] + list(range(1, 10))))
            entry = score.grade_entry(path, 24, {"f1": {1}})
            self.assertEqual(entry["score"], 0)
            self.assertIn("error", entry)

    def test_exception_is_not_a_witness(self):
        self.faults[0]["new"] = "    if x == 3: return 1/0\n    if x == 0: return -1"
        self.save_faults()
        report, detections = score.inspect_task(self.folder)
        self.assertEqual(detections["f0"], {0})
        self.assertEqual(report["faults"][0]["exception_count"], 1)

    def test_bad_edits(self):
        for replacement, message in [
            ("    if x == 0: return 1/0", "no witness"),
            ("    if x == 1: return -2\n    if x == 0: return 0", "duplicates detection"),
            ("    if x == 0: return case.pop('x')", "mutated input"),
            ("    global n\n    n = 1 - globals().get('n', 0)\n    if x == 0: return n", "inconsistent"),
        ]:
            with self.subTest(message=message):
                self.faults[0]["new"] = replacement
                self.save_faults()
                with self.assertRaisesRegex(ValueError, message):
                    score.inspect_task(self.folder)

    def test_bad_pools(self):
        path = self.folder / "pool.py"
        path.write_text("def cases(): return [{}] * 24")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            score.read_pool(path)
        path.write_text("def cases():\n    global n\n    n = globals().get('n', 24) + 1\n"
                        "    return [{'x': i} for i in range(n)]")
        with self.assertRaisesRegex(ValueError, "changed"):
            score.read_pool(path)


if __name__ == "__main__":
    unittest.main()
