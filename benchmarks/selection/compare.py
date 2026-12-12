"""Summarize paired results and compute an exact random-choice reference."""
import json
import argparse
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent


def compare(results):
    tasks = results["tasks"]
    arms = results["runs"]
    report = {}
    totals = dict(both=0, standard_only=0, persona_only=0, neither=0)
    expectation = 0.0
    for name, info in tasks.items():
        n = info["pool_size"]
        expected = sum(1 - comb(n-f['witness_count'], 10)/comb(n, 10) for f in info["faults"])
        expectation += expected
        all_ids = {f["id"] for f in info["faults"]}
        data = {"random_expected":round(expected, 3)}
        for run in ("1", "2"):
            a, b = [set(arms[g][run]["tasks"][name]["caught"]) for g in ("standard", "persona")]
            cells = dict(both=sorted(a & b), standard_only=sorted(a-b),
                         persona_only=sorted(b-a), neither=sorted(all_ids - (a | b)))
            for key, ids in cells.items():
                totals[key] += len(ids)
            data[run] = cells
        report[name] = data
    count = sum(totals.values())
    diff = totals["persona_only"] - totals["standard_only"]
    wins = [arms["persona"][run]["score"] - arms["standard"][run]["score"] for run in ("1","2")]
    assert diff == sum(wins) and count == results['aggregate']['standard']['possible']
    return dict(paired_counts=totals, difference_points=round(100*diff/count, 3),
                gain_per_round=wins, target_reached=10*diff >= count and min(wins)>0,
                random_expected_per_round=round(expectation, 3), details=report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--large", action="store_true")
    if parser.parse_args().large:
        HERE = HERE / "large"
    data = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
    report = compare(data)
    for task, details in report["details"].items():
        scores = [data["runs"][arm][r]["tasks"][task]["score"]
                  for r in ("1", "2") for arm in ("standard", "persona")]
        print(task, 'Standard, skill for each round', scores, 'Random expectation', details["random_expected"])
    print({k:v for k,v in report.items() if k != 'details'})
    (HERE / 'comparison.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
