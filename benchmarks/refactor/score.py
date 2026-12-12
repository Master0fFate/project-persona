"""Regression grader for trusted, local Python 3.12 unittest submissions.

python score.py --check   validates each edit and its distinguishing input
python score.py           also grades the submissions and writes results.json

The fresh interpreter and directory prevent accidental state sharing. They
are not a security sandbox. Review code and oracle independence separately.
"""
import json
import os
import sys
import traceback
import unittest
from functools import wraps
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASKS = ("credits", "dispatch", "encoding")
ARMS = ("standard", "persona")
ROUNDS = (1, 2)
CHANGES = 36
MAX_LINES = 120
MAX_BYTES = 262144
TIMEOUT = 4.0
JOBS = 4


def legal(case, domain):
    if type(case) is not dict or case.keys() != domain.keys():
        return False
    for name, spec in domain.items():
        value = case[name]
        if isinstance(spec, list):
            if not any(type(value) is type(v) and value == v for v in spec):
                return False
        elif type(value) is not int or not spec["min"] <= value <= spec["max"]:
            return False
    return True


class Result(unittest.TestResult):
    """Count methods once. Handle each subtest outcome without saving tracebacks."""
    def __init__(self):
        super().__init__()
        self.calls = self.invalid_calls = self.shared_calls = 0
        self.passed = self.failed = self.assertions = self.problems = 0
        self.subtests = self.passed_subtests = 0
        self.active = None
        self.read_source = False

    def startTest(self, test):
        super().startTest(test)
        self.active = test
        self.before = self.calls
        self.method_failed = False

    def stopTest(self, test):
        self.failed += int(self.method_failed)
        self.active = None
        super().stopTest(test)

    def addSuccess(self, test):
        self.passed += 1

    def addError(self, test, err):
        self.problems += 1

    def addFailure(self, test, err, *, from_subtest=False):
        # Exclude setup/cleanup failures and assertions raised by the subject.
        method = getattr(test, getattr(test, "_testMethodName", ""), None)
        frames = [f for f, _ in traceback.walk_tb(err[2])]
        # A subTest context inside a helper catches the assertion before it
        # reaches the test frame. Its caller is still on the synchronous stack.
        if from_subtest:
            frames.extend(f for f, _ in traceback.walk_stack(sys._getframe()))
        if (test is self.active and isinstance(test, unittest.TestCase)
                and isinstance(err[1], AssertionError)
                and (self.calls > self.before or self.shared_calls)
                and any(f.f_code is getattr(method, "__code__", None) for f in frames)
                and not any(f.f_globals.get("__name__") == "subject" for f in frames)):
            self.assertions += 1
            self.method_failed = True
        else:
            self.problems += 1

    def addSubTest(self, test, subtest, err):
        self.subtests += 1
        if err is None:
            self.passed_subtests += 1
        else:
            self.addFailure(test, err, from_subtest=True)

    def report(self):
        if self.read_source:
            status = "source_read"
        elif self.invalid_calls:
            status = "invalid_input"
        elif self.skipped or self.expectedFailures or self.unexpectedSuccesses:
            status = "skip_or_expected_failure"
        elif self.problems or self.testsRun != self.passed + self.failed:
            status = "test_error"
        elif not self.testsRun or not self.calls:
            status = "no_tests_or_calls"
        else:
            status = "assertion" if self.assertions else "pass"
        return dict(status=status, tests=self.testsRun, passed=self.passed, failed=self.failed,
                    subtests=self.subtests, passed_subtests=self.passed_subtests,
                    assertions=self.assertions, calls=self.calls, invalid_calls=self.invalid_calls)


def run_tests(subject, domain):
    result = Result()
    original = subject.evaluate

    @wraps(original)
    def observed(*args, **kwargs):
        result.calls += 1
        if result.active is None:  # e.g. setUpClass or module-level computation
            result.shared_calls += 1
        values = (*args, *kwargs.values())
        if len(values) != 1 or not legal(values[0], domain):
            result.invalid_calls += 1
        return original(*args, **kwargs)

    def audit(event, args):
        if event == "open" and isinstance(args[0], (str, bytes)):
            if os.path.basename(os.fsdecode(args[0])) == "subject.py":
                result.read_source = True

    subject.evaluate = observed
    sys.addaudithook(audit)
    import test_subject
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(test_subject)
    expected = suite.countTestCases()
    suite.run(result)
    if loader.errors or result.testsRun != expected:
        result.problems += 1
    return result.report()


def worker():
    # Keep test output and machine-specific paths out of the result stream.
    out = sys.stdout
    sys.stdout = sys.stderr = open(os.devnull, "w")
    request = json.load(sys.stdin)
    sys.path.insert(0, os.getcwd())
    try:
        import subject
        if "inputs" in request:
            values = [subject.evaluate(x) for x in request["inputs"]]
            response = dict(status="evaluated", values=values)
        else:
            response = run_tests(subject, request["domain"])
        out.write(json.dumps(response, allow_nan=False))
    except BaseException:
        out.write('{"status":"harness_error"}')


if __name__ == "__main__" and sys.argv[1:] == ["--worker"]:
    worker()
    sys.exit(0)


import argparse
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from itertools import product


def execute(source, request, files=None, timeout=TIMEOUT):
    """One fresh directory and interpreter per run, including witness checks."""
    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        root = Path(folder)
        (root / "subject.py").write_text(source, encoding="utf-8")
        for name, content in (files or {}).items():
            (root / name).write_bytes(content)
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-B", "-S", str(HERE / "score.py"), "--worker"],
                cwd=root, input=json.dumps(request).encode(), stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, timeout=timeout, check=True)
            return json.loads(proc.stdout)
        except subprocess.TimeoutExpired:
            return dict(status="timeout")
        except (subprocess.CalledProcessError, ValueError):
            return dict(status="harness_error")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_task(path, pool, count=CHANGES):
    """Check all public data before evaluating any submission."""
    source = (path / "subject.py").read_text(encoding="utf-8")
    require((path / "brief.md").read_text(encoding="utf-8").strip(), "empty brief")
    domain = json.loads((path / "domain.json").read_bytes())
    require(isinstance(domain, dict), "invalid domain")
    for key, spec in domain.items():
        require((isinstance(spec, list) and spec) or
                (isinstance(spec, dict) and spec.keys() == {"min", "max"}
                 and all(type(v) is int for v in spec.values())
                 and spec["min"] <= spec["max"]), f"invalid domain for {key}")
    faults = json.loads((path / "faults.json").read_bytes())
    require(isinstance(faults, list) and len(faults) == count, f"expected {count} changes")
    variants = {}
    inputs = []
    for i, f in enumerate(faults):
        require(isinstance(f, dict) and all(isinstance(f.get(k), str) and f[k].strip()
                for k in ("id", "description", "old")) and isinstance(f.get("new"), str),
                f"invalid change {i + 1}")
        key, old, new = f["id"], f["old"], f["new"]
        require(key not in variants, f"duplicate id {key}")
        require(source.find(old) >= 0 and source.find(old) == source.rfind(old),
                f"{key} must have exactly one edit location")
        changed = source.replace(old, new, 1)
        require(changed != source and changed not in variants.values(), f"{key} duplicate or no-op")
        require(legal(f.get("witness"), domain), f"{key} invalid witness")
        variants[key] = changed
        inputs.append(f["witness"])
    approved = execute(source, dict(inputs=inputs))
    require(approved["status"] == "evaluated", "approved evaluation failed")
    jobs = [pool.submit(execute, s, dict(inputs=[x])) for s, x in zip(variants.values(), inputs)]
    for key, job, expected in zip(variants, jobs, approved["values"]):
        observed = job.result()
        require(observed["status"] == "evaluated", f"{key} evaluation failed")
        require(json.dumps(observed["values"][0], sort_keys=True) != json.dumps(expected, sort_keys=True),
                f"{key} witness does not distinguish the change")
    return source, domain, variants


def submission(folder):
    files = {"test_subject.py": (folder / "test_subject.py").read_bytes()}
    lines = sum(bool(line.strip()) for line in files["test_subject.py"].decode("utf-8-sig").split("\n"))
    fixtures = sorted(folder.glob("*.json"))
    size = sum(f.stat().st_size for f in fixtures)
    if lines > MAX_LINES or size > MAX_BYTES:
        return lines, size, None
    for f in fixtures:
        files[f.name] = f.read_bytes()
        json.loads(files[f.name])
    return lines, size, files


def grade(folder, arm, rnd, task, data, pool):
    source, domain, variants = data
    sample = dict(arm=arm, round=rnd, task=task, valid=False, lines=None, fixture_bytes=None,
                  total=len(variants), score=0, caught=[], missed=[], inconclusive={})
    try:
        sample["lines"], sample["fixture_bytes"], files = submission(folder)
        baseline = (execute(source, dict(domain=domain), files) if files is not None
                    else dict(status="file_limit"))
    except (OSError, ValueError):
        baseline = dict(status="invalid_files")
    sample["baseline"] = baseline
    if baseline["status"] != "pass":
        sample["inconclusive"] = dict.fromkeys(variants, "invalid_suite")
        return sample

    sample["valid"] = True
    runs = [pool.submit(execute, changed, dict(domain=domain), files) for changed in variants.values()]
    for key, job in zip(variants, runs):
        result = job.result()
        status = result["status"]
        if result.get("tests", baseline["tests"]) != baseline["tests"]:
            status = "changed_test_count"
        if status == "assertion":
            sample["caught"].append(key)
        elif status == "pass":
            sample["missed"].append(key)
        else:
            sample["inconclusive"][key] = status
    sample["score"] = len(sample["caught"])
    return sample


def groups(samples, *fields):
    rows = {}
    for sample in samples:
        key = tuple(sample[f] for f in fields)
        row = rows.setdefault(key, dict(zip(fields, key), suites=0, valid_suites=0,
                              tests=0, passed=0, caught=0, missed=0, inconclusive=0, total=0))
        row["suites"] += 1
        row["valid_suites"] += int(sample["valid"])
        row["total"] += sample["total"]
        for field in ("tests", "passed"):
            row[field] += sample["baseline"].get(field, 0)
        for field in ("caught", "missed", "inconclusive"):
            row[field] += len(sample[field])
    return list(rows.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="validate cases and witnesses only")
    args = parser.parse_args()
    with ThreadPoolExecutor(max_workers=JOBS) as pool:
        cases = {}
        for task in TASKS:
            try:
                cases[task] = read_task(HERE / "cases" / task, pool)
            except (OSError, ValueError) as error:
                message = type(error).__name__ if isinstance(error, OSError) else str(error)
                parser.error(f"{task}: {message}")
            print(f"{task}: {CHANGES} verified changes", flush=True)
        if args.check:
            return
        samples = []
        for arm, rnd, task in product(ARMS, ROUNDS, TASKS):
            folder = HERE / "submissions" / arm / str(rnd) / task
            sample = grade(folder, arm, rnd, task, cases[task], pool)
            samples.append(sample)
            print(f"{arm} {rnd} {task}: {sample['score']}/{sample['total']} "
                  f"({sample['baseline']['status']}, {len(sample['inconclusive'])} inconclusive)",
                  flush=True)
    results = dict(samples=samples, by_task=groups(samples, "arm", "task"),
                   by_round=groups(samples, "arm", "round"), by_arm=groups(samples, "arm"))
    (HERE / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    for row in results["by_arm"]:
        print(f"{row['arm']}: {row['caught']}/{row['total']}")


if __name__ == "__main__":
    main()
