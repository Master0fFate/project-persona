"""Score a fixed regression pool against trusted local Python sources."""
import argparse
import copy
import json
from pathlib import Path
import sys
import types

TASKS = ("returns", "queue", "transit", "booking")
LARGE_TASKS = ("parcels", "print", "rental")
ARMS = ("standard", "persona")
RUNS = ("1", "2")
FAULTS = 24
PICKS = 10


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    """Use object-key order independent JSON. Preserve array order and JSON types."""
    text = json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))
    require(json.loads(text) == value, "value does not round-trip through JSON")
    return text


def load(path, source, name):
    module = types.ModuleType(f"_trial_{path.parent.name}_{path.stem}")
    module.__file__ = str(path)
    sys.modules[module.__name__] = module
    exec(compile(source, str(path), "exec"), module.__dict__)
    function = getattr(module, name)
    require(callable(function), f"{name} must be callable")
    return function


def read_pool(path):
    source = path.read_text(encoding="utf-8")
    cases = load(path, source, "cases")
    pool = cases()
    require(type(pool) is list and len(pool) >= PICKS, "pool is too small or not a list")
    require(all(type(row) is dict for row in pool), "each input must be an object")
    require(len({canonical(row) for row in pool}) == len(pool), "duplicate pool input")
    baseline = canonical(pool)
    require(baseline == canonical(cases()) == canonical(pool), "pool changed on repeat")
    require(baseline == canonical(load(path, source, "cases")()), "pool changed on reload")
    return pool


def outputs(path, source, pool, reference=False):
    evaluate = load(path, source, "evaluate")

    def run(i):
        case = copy.deepcopy(pool[i])
        try:
            value = evaluate(case)
        except Exception as exc:
            if reference:
                raise ValueError(f"reference raised {exc!r} on input {i}") from exc
            # Every valid output is a string here, even JSON null. Exceptions never score.
            result = None
        else:
            result = canonical(value)
        require(canonical(case) == canonical(pool[i]), f"mutated input {i}")
        return result

    first = [run(i) for i in range(len(pool))]
    for i in reversed(range(len(pool))):
        require(run(i) == first[i], f"inconsistent output on input {i}")
    return first


def inspect_task(folder, fault_count=FAULTS):
    pool = read_pool(folder / "pool.py")
    path = folder / "subject.py"
    source = path.read_text(encoding="utf-8")
    expected = outputs(path, source, pool, reference=True)
    faults = json.loads((folder / "faults.json").read_text(encoding="utf-8"))
    require(type(faults) is list and len(faults) == fault_count, f"need {fault_count} faults")
    detections = {}
    seen = {}
    report = []
    for pos, fault in enumerate(faults):
        try:
            key, label, old, new = (fault[k] for k in ("id", "description", "old", "new"))
            require(type(key) in (int, str) and str(key).strip(), "invalid id")
            require(key not in detections, f"duplicate id {key}")
            require(isinstance(label, str) and label.strip(), "missing description")
            require(isinstance(old, str) and old and source.count(old) == 1, "old must occur once")
            require(isinstance(new, str) and old != new, "invalid replacement")
            actual = outputs(path, source.replace(old, new, 1), pool)
            hits = frozenset(i for i, (a, b) in enumerate(zip(expected, actual, strict=True))
                             if b is not None and a != b)
            require(hits, f"no witness for {key}")
            require(hits not in seen, f"{key} duplicates detection set of {seen.get(hits)}")
            seen[hits] = key
            detections[key] = hits
            report.append(dict(id=key, description=label, first_witness=min(hits),
                               witness_count=len(hits), exception_count=actual.count(None)))
        except Exception as exc:
            raise ValueError(f"fault at index {pos}: {exc}") from exc
    return {"pool_size": len(pool), "faults": report}, detections


def grade_entry(path, size, detections):
    try:
        picks = json.loads(path.read_text(encoding="utf-8"))
        require(type(picks) is list and len(picks) == PICKS, f"need an array of {PICKS} indices")
        require(all(type(i) is int and 0 <= i < size for i in picks), "invalid index")
        require(len(set(picks)) == PICKS, "duplicate index")
    except (OSError, ValueError, RecursionError) as exc:
        return {"score": 0, "caught": [], "error": exc.strerror if isinstance(exc, OSError) else str(exc)}
    caught = [key for key, hits in detections.items() if not hits.isdisjoint(picks)]
    return {"score": len(caught), "caught": caught, "indices": picks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="validate only the fixtures")
    parser.add_argument("--large", action="store_true", help="score the three larger programs")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    names, count = TASKS, FAULTS
    if args.large:
        root = root / 'large'
        names, count = LARGE_TASKS, 48
    tasks = {}
    detections = {}
    for task in names:
        try:
            tasks[task], detections[task] = inspect_task(root / "cases" / task, count)
        except Exception as exc:
            parser.error(f"{task}: {exc}")
        print(f"{task}: {tasks[task]['pool_size']} inputs, {count} valid faults")
    if args.check:
        return

    runs = {}
    aggregate = {}
    for arm in ARMS:
        runs[arm] = {}
        totals = dict.fromkeys(names, 0)
        invalid = 0
        for run in RUNS:
            entries = {}
            for task in names:
                path = root / "submissions" / arm / run / f"{task}.json"
                entry = grade_entry(path, tasks[task]["pool_size"], detections[task])
                if "error" in entry:
                    print(f"{arm}/{run}/{task}: 0/{count} INVALID: {entry['error']}")
                    invalid += 1
                entries[task] = entry
                totals[task] += entry["score"]
            score = sum(entry["score"] for entry in entries.values())
            runs[arm][run] = dict(tasks=entries, score=score, possible=count * len(names))
        aggregate[arm] = dict(by_task=totals, invalid=invalid, score=sum(totals.values()),
                              possible=count * len(names) * len(RUNS))
        print(f"{arm}: {aggregate[arm]['score']}/{aggregate[arm]['possible']}, {invalid} invalid")
    result = dict(tasks=tasks, runs=runs, aggregate=aggregate)
    (root / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
