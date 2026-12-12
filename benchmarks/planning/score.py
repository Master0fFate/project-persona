"""Count feasible interaction pairs from the supplied manual plans. No planner dependency."""
from itertools import product, combinations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def interactions(row):
    return set(combinations(sorted(row.items()), 2))


def score(task, file):
    fields = task['factors']
    def allowed(row):
        return (isinstance(row, dict) and row.keys() == fields.keys()
                and all(v in fields[k] for k, v in row.items())
                and not any(all(row[k] == v for k, v in rule.items()) for rule in task['exclude']))
    possible = set()
    for values in product(*fields.values()):
        row = dict(zip(fields, values))
        if allowed(row):
            possible.update(interactions(row))
    hits, valid = set(), []
    try:
        submitted = json.loads(file.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        submitted = []
    if not isinstance(submitted, list):
        submitted = []
    for row in submitted[:task['budget']]:
        if allowed(row) and row not in valid:
            valid.append(row)
            hits.update(interactions(row))
    assert hits <= possible
    return dict(budget=task['budget'], submitted=len(submitted), valid=len(valid),
                discarded=len(submitted)-len(valid), possible=len(possible),
                covered=len(hits), missed=len(possible-hits), gaps=sorted(possible-hits))


def main():
    report = {}
    for group in ('baseline', 'persona'):
        rows = {}
        for case in sorted((ROOT/'cases').glob('*.json')):
            task = json.loads(case.read_text(encoding='utf-8'))
            for run in (1, 2):
                key = f'{case.stem}-{group}-{run}'
                rows[key] = score(task, ROOT/'plans'/(key+'.json'))
                print(key, rows[key]['covered'], '/', rows[key]['possible'])
        total = {k:sum(r[k] for r in rows.values()) for k in next(iter(rows.values())) if k != 'gaps'}
        print(group, total)
        report[group] = dict(totals=total, plans=rows)
    (ROOT/'results.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
