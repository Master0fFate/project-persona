"""Small independent fixtures. Run with python -B -m unittest test_score."""
import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import score

MODULE = """def evaluate(case):
    if case['x'] == 0:
        return 10
    return 20
"""
DOMAIN = {"x": {"min": 0, "max": 1}}
FAULTS = [
    dict(id="zero", description="Change zero", old="return 10", new="return 11", witness={"x": 0}),
    dict(id="one", description="Change one", old="return 20", new="return 21", witness={"x": 1}),
]
HEADER = """import unittest
from subject import evaluate
class Tests(unittest.TestCase):
"""
TEST = HEADER + """    def test_zero(self):
        self.assertEqual(evaluate({'x': 0}), 10)
"""


def run(text, module=MODULE, **kwargs):
    return score.execute(module, dict(domain=DOMAIN), {"test_subject.py": text.encode()}, **kwargs)


class WorkerTests(unittest.TestCase):
    def test_subtests_and_setup(self):
        text = HEADER + """    def setUp(self):
        self.zero = evaluate(case={'x': 0})
    def test_a(self):
        for i in [1, 2]:
            with self.subTest(i=i):
                self.assertEqual(self.zero, 10)
    def test_b(self):
        self.assertEqual(evaluate({'x': 1}), 20)
"""
        good = run(text)
        self.assertEqual((good["status"], good["tests"], good["passed"], good["passed_subtests"]),
                         ("pass", 2, 2, 2))
        bad = run(text, MODULE.replace("10", "11"))
        self.assertEqual((bad["status"], bad["passed"], bad["failed"], bad["assertions"]),
                         ("assertion", 1, 1, 2))

    def test_subtest_inside_helper(self):
        text = HEADER + """    def compare_example(self):
        with self.subTest(case=0):
            self.assertEqual(evaluate({'x': 0}), 10)
    def test_call(self):
        self.compare_example()
"""
        changed = MODULE.replace('10', '11')
        self.assertEqual(run(text)['status'], 'pass')
        self.assertEqual(run(text, changed)['status'], 'assertion')
        setup = text.replace('def test_call(self):', 'def setUp(self):') + "    def test_a(self): pass\n"
        self.assertEqual(run(setup, changed)['status'], 'test_error')
        self.assertEqual(run(text, MODULE.replace('return 10', 'assert False'))['status'], 'test_error')

    def test_class_setup(self):
        text = HEADER + """    @classmethod
    def setUpClass(cls):
        cls.zero = evaluate({'x': 0})
    def test_a(self):
        self.assertEqual(self.zero, 10)
"""
        self.assertEqual(run(text, MODULE.replace("10", "11"))["status"], "assertion")

    def test_bad_evidence_earns_no_credit(self):
        cases = [
            ("raise AssertionError()", "harness_error"),
            ("import subject", "no_tests_or_calls"),
            (TEST.replace("evaluate({'x': 0})", "10"), "no_tests_or_calls"),
            (TEST.replace("test_zero", "setUp") + "    def test_z(self): pass", "test_error"),
            (TEST + "    def test_b(self): self.skipTest('skip')", "skip_or_expected_failure"),
            (TEST + "    def test_b(self):\n        with self.subTest(): 1 / 0", "test_error"),
            (TEST + "    def test_b(self): open('subject.py').close()", "source_read"),
            (TEST + "    def test_x(self): raise RuntimeError()", "test_error"),
            (TEST.replace("0}), 10", "True}), 20"), "invalid_input"),
            (TEST.replace("0}), 10", "2}), 20"), "invalid_input"),
            (TEST.replace("0}), 10", "0, 'y':1}), 10"), "invalid_input"),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(run(text, MODULE.replace("10", "11"))["status"], expected)
        self.assertEqual(run(TEST, MODULE.replace("return 10", "assert False"))["status"], "test_error")
        self.assertEqual(run("while True: pass", timeout=.2)["status"], "timeout")

    def test_domain_types(self):
        self.assertTrue(score.legal({"x": 1}, DOMAIN))
        self.assertFalse(score.legal({"x": 1.0}, DOMAIN))
        self.assertFalse(score.legal({"x": 1}, {"x": [True]}))
        self.assertFalse(score.legal({}, DOMAIN))
        self.assertTrue(score.legal({"x": None}, {"x": ["yes", None]}))


class GradingTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory(dir=score.HERE)))
        self.pool = self.enterContext(ThreadPoolExecutor(max_workers=2))
        self.write("subject.py", MODULE)
        self.write("brief.md", "Example")
        self.write("domain.json", json.dumps(DOMAIN))
        self.write("faults.json", json.dumps(FAULTS))

    def write(self, name, text):
        (self.path / name).write_text(text, encoding="utf-8")

    def data(self):
        return score.read_task(self.path, self.pool, count=2)

    def test_witness_validation(self):
        for edit, reason in [
            (dict(witness={"x": 3}), "invalid witness"),
            (dict(witness={"x": 0}), "does not distinguish"),
            (dict(old="return"), "exactly one"),
            (dict(id="zero"), "duplicate id"),
            (dict(old="return 10", new="return 11"), "duplicate or no-op"),
            (dict(new="raise ValueError()"), "evaluation failed"),
        ]:
            with self.subTest(edit=edit), self.assertRaisesRegex(ValueError, reason):
                self.write("faults.json", json.dumps([FAULTS[0], FAULTS[1] | edit]))
                self.data()

    def test_suite_and_aggregate(self):
        data = self.data()
        suite = self.path / "suite"
        suite.mkdir()
        (suite / "input.json").write_text('{"x":0}', encoding="utf-8")
        (suite / "other.py").write_text("raise Exception()", encoding="utf-8")
        text = """import json, os
assert set(os.listdir()) == {'test_subject.py', 'input.json', 'subject.py'}
print('ignored output')
""" + TEST.replace("{'x': 0}", "json.load(open('input.json'))")
        (suite / "test_subject.py").write_text(text, encoding="utf-8")
        first = score.grade(suite, "standard", 1, "tiny", data, self.pool)
        self.assertTrue(first["valid"])
        self.assertEqual((first["caught"], first["missed"], first["score"]), (["zero"], ["one"], 1))
        (suite / "test_subject.py").write_text(TEST.replace(", 10)", ", 11)"), encoding="utf-8")
        second = score.grade(suite, "standard", 2, "tiny", data, self.pool)
        self.assertFalse(second["valid"])
        self.assertEqual(second["score"], 0)
        rows = score.groups([first, second], "arm")
        self.assertEqual(rows, [dict(arm="standard", suites=2, valid_suites=1, tests=2,
                                   passed=1, caught=1, missed=1, inconclusive=2, total=4)])
        self.assertNotIn(str(score.HERE), json.dumps([first, second]))

    def test_inconclusive_changed_run(self):
        self.write("test_subject.py", TEST)
        data = MODULE, DOMAIN, {"broken": MODULE.replace("return 10", "raise RuntimeError()")}
        sample = score.grade(self.path, "standard", 1, "tiny", data, self.pool)
        self.assertTrue(sample["valid"])
        self.assertEqual(sample["inconclusive"], {"broken": "test_error"})
        self.assertEqual(sample["score"], 0)

    def test_limits(self):
        self.write("domain.json", "0" + " " * (score.MAX_BYTES - 1))
        (self.path / "faults.json").unlink()
        self.write("test_subject.py", "\n\npass\n" * score.MAX_LINES)
        self.assertIsNotNone(score.submission(self.path)[2])
        self.write("extra.json", "0")
        self.assertIsNone(score.submission(self.path)[2])
        (self.path / "extra.json").unlink()
        self.write("test_subject.py", "pass\n" * (score.MAX_LINES + 1))
        self.assertIsNone(score.submission(self.path)[2])


if __name__ == "__main__":
    unittest.main()
