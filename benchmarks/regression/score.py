#!/usr/bin/env python3
"""Compare matched unittest suites against independently witnessed source edits."""
import argparse
import hashlib
import inspect
import itertools
import json
import os
from pathlib import Path
import random
import signal
import subprocess
import sys
import tempfile
import traceback
import unittest
from collections import Counter


def probe():
    import solution
    funcs = [(name, fn) for name, fn in inspect.getmembers(solution, inspect.isfunction)
             if not name.startswith("_") and fn.__module__ == "solution"]
    if len(funcs) != 1:
        raise ValueError(f"Expected one public function, found {[name for name, _ in funcs]}")
    name, fn = funcs[0]
    args = json.loads(Path("args.json").read_text(encoding="utf-8"))
    inspect.signature(fn).bind(*args)
    try:
        value = fn(*args)
    except Exception as error:
        return {"function": name, "raises": type(error).__qualname__, "args": repr(error.args)}
    return {"function": name, "type": type(value).__qualname__, "returns": repr(value)}


def run_suite():
    import solution  # Load independently of the test module.
    import submission
    loader = unittest.TestLoader()
    tests = loader.loadTestsFromModule(submission)
    if loader.errors:
        raise RuntimeError(loader.errors[0])
    started, passed, broken, errors = [], [], [], []
    original = unittest.TestCase._callTestMethod

    def track_method(test, method):
        test._score_active = True
        try:
            return original(test, method)
        except BaseException as error:
            test._score_error = error
            raise
        finally:
            test._score_active = False

    unittest.TestCase._callTestMethod = track_method

    class Result(unittest.TestResult):
        def startTest(self, test):
            super().startTest(test)
            started.append(test.id())

        def addSuccess(self, test):
            passed.append(test.id())
            super().addSuccess(test)

        def record(self, test, err, inside):
            if inside:
                broken.append(test.id())
            errors.append({"test": test.id(), "in_method": inside,
                           "error": err[0].__name__, "message": str(err[1])[:250]})

        def addSubTest(self, test, subtest, err):
            if err:
                self.record(test, err, getattr(test, "_score_active", False))
            super().addSubTest(test, subtest, err)

        def addFailure(self, test, err):
            self.record(test, err, getattr(test, "_score_error", None) is err[1])
            super().addFailure(test, err)

        def addError(self, test, err):
            self.record(test, err, getattr(test, "_score_error", None) is err[1])
            super().addError(test, err)

    result = Result()
    tests.run(result)
    duplicates = sorted(k for k, n in Counter(started).items() if n > 1)
    return {"ran": result.testsRun, "ok": result.wasSuccessful(),
            "passed": sorted(set(passed) - set(duplicates)),
            "failed_in_method": sorted(set(broken) - set(duplicates)),
            "duplicates": duplicates, "errors": errors,
            "skipped": [t.id() for t, _ in result.skipped],
            "expected_failures": [t.id() for t, _ in result.expectedFailures],
            "unexpected_successes": [t.id() for t in result.unexpectedSuccesses]}


def worker(mode):
    sys.path[0] = os.getcwd()
    random.seed(0)
    try:
        outcome = probe() if mode == "probe" else run_suite()
    except BaseException:
        outcome = {"problem": traceback.format_exc(limit=5)[-1200:].replace(os.getcwd(), "<run>")}
    Path("out.json").write_text(json.dumps(outcome), encoding="utf-8")


def execute(source, timeout, *, suite=None, args=None):
    with tempfile.TemporaryDirectory(prefix="score-") as directory:
        work = Path(directory)
        (work / "solution.py").write_bytes(source)
        if suite is None:
            (work / "args.json").write_text(json.dumps(args), encoding="utf-8")
        else:
            (work / "submission.py").write_bytes(suite)
        cmd = [sys.executable, "-B", "-S", str(Path(__file__).resolve()),
               "--worker", "probe" if suite is None else "test"]
        env = {"PYTHONHASHSEED": "0", "PYTHONUTF8": "1", "TZ": "UTC", "LC_ALL": "C",
               "PATH": os.defpath, "HOME": directory, "TMPDIR": directory}
        if "SYSTEMROOT" in os.environ:
            env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
        proc = subprocess.Popen(cmd, cwd=work, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                start_new_session=(os.name == "posix"))
        try:
            proc.wait(timeout)
        except subprocess.TimeoutExpired:
            if os.name == "posix":
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            else:
                proc.kill()
            proc.wait()
            return {"problem": "timeout"}
        if proc.returncode or not (work / "out.json").exists():
            return {"problem": f"worker exited with code {proc.returncode} without a valid result"}
        return json.loads((work / "out.json").read_text(encoding="utf-8"))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def validate(folder, source, timeout):
    specs = json.loads((folder / "mutants.json").read_text(encoding="utf-8"))
    if not isinstance(specs, list) or not specs:
        raise ValueError(f"{folder.name}: expected a nonempty array of mutations")
    variants, details = {}, {}
    for spec in specs:
        key = str(spec["id"])
        old, new = spec["old"].encode(), spec["new"].encode()
        args = spec["witness"]
        label = f"{folder.name}/{key}"
        if not key or key in variants or not old or old == new or source.count(old) != 1:
            raise ValueError(f"{label}: duplicate ID, unchanged, absent or ambiguous edit")
        changed = source.replace(old, new, 1)
        if changed in variants.values() or not isinstance(args, list):
            raise ValueError(f"{label}: duplicate mutant or invalid witness argument list")
        clean = execute(source, timeout, args=args)
        mutant = execute(changed, timeout, args=args)
        if ("problem" in clean or "raises" in clean or "problem" in mutant or clean == mutant
                or clean["function"] != mutant["function"]):
            raise ValueError(f"{label}: witness failed validation: {clean} vs {mutant}")
        variants[key] = changed
        details[key] = {"description": spec["description"], "sha256": sha(changed),
                        "witness": args, "original": clean, "changed": mutant}
    return variants, details


def grade(path, source, variants, timeout):
    suite = path.read_bytes() if path.is_file() else None
    clean = execute(source, timeout, suite=suite) if suite is not None else {"problem": "missing suite"}
    eligible = set(clean.get("passed", []))
    valid = bool(clean.get("ok") and eligible and not clean["duplicates"])
    rows = {}
    for key, changed in variants.items():
        row = {"detected": False, "by": [], "status": "invalid_clean"}
        if valid:
            result = execute(changed, timeout, suite=suite)
            hits = sorted(eligible.intersection(result.get("failed_in_method", [])))
            if hits:
                row.update(detected=True, by=hits, status="detected")
            elif eligible.issubset(result.get("passed", [])) and result.get("ok"):
                row["status"] = "survived"
            else:
                row["status"] = "inconclusive"
            if row["status"] == "inconclusive":
                row["run"] = result
        rows[key] = row
    return {"sha256": sha(suite) if suite is not None else None, "valid": valid,
            "clean": clean, "mutants": rows, **counts(list(rows.values()))}


def counts(rows):
    tally = Counter(row["status"] for row in rows)
    return {"total": len(rows), **{status: tally[status] for status in
            ("detected", "survived", "inconclusive", "invalid_clean")},
            "percent": round(100 * tally["detected"] / len(rows), 2)}


def compare(cases, groups):
    paired = []
    for a, b in itertools.combinations(groups, 2):
        pairs = {"both": [], "a_only": [], "b_only": [], "neither": []}
        for slug, case in cases.items():
            for key in case["mutants"]:
                x, y = [case["suites"][g]["mutants"][key]["detected"] for g in (a, b)]
                outcome = "both" if x and y else "a_only" if x else "b_only" if y else "neither"
                pairs[outcome].append([slug, key])
        paired.append({"a": a, "b": b, "counts": {k: len(v) for k, v in pairs.items()},
                       "b_minus_a": len(pairs["b_only"]) - len(pairs["a_only"]), "ids": pairs})
    return paired


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--timeout", type=float, default=4.0, help="seconds per interpreter")
    parser.add_argument("--output", type=Path, default=Path("results.json"))
    opts = parser.parse_args()
    base = opts.root.resolve()
    if not 0 < opts.timeout < float("inf"):
        parser.error("timeout must be positive and finite")
    dirs = sorted(d for d in (base / "cases").iterdir() if d.is_dir() and not d.name.startswith("."))
    groups = sorted(d.name for d in (base / "suites").iterdir() if d.is_dir()
                    and not d.name.startswith(".") and d.name != "__pycache__")
    if not dirs or not {"baseline", "persona"}.issubset(groups):
        parser.error("expected cases, baseline and persona directories")
    cases = {}
    for folder in dirs:
        source = (folder / "solution.py").read_bytes()
        variants, details = validate(folder, source, opts.timeout)
        suites = {g: grade(base / "suites" / g / (folder.name + ".py"), source, variants, opts.timeout)
                  for g in groups}
        cases[folder.name] = {"sha256": sha(source), "mutants": details, "suites": suites}
        print(folder.name, *(f"{g} {s['detected']}/{s['total']}" + ("" if s["valid"] else " INVALID")
                             for g, s in suites.items()), flush=True)
    summary = {}
    for g in groups:
        suites = [case["suites"][g] for case in cases.values()]
        summary[g] = {**counts([row for s in suites for row in s["mutants"].values()]),
                      "valid_suites": sum(s["valid"] for s in suites), "suite_count": len(suites)}
        print(g, summary[g])
    paired = compare(cases, groups)
    for pair in paired:
        print(pair["a"], "vs", pair["b"], pair["counts"])
    report = {"python": sys.version.split()[0], "timeout_seconds": opts.timeout,
              "summary": summary, "paired": paired, "cases": cases}
    output = base / opts.output
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        worker(sys.argv[2])
    else:
        main()
