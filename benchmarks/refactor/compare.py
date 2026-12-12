"""Pair submissions by task, round and fault ID. The rounds reuse the same 108 faults."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def compare(results):
    outcomes, scores = {}, {}
    for entry in results['samples']:
        pair = f"{entry['task']}-{entry['round']}"
        table = outcomes.setdefault(pair, {})
        table[entry['arm']] = set(entry['caught'])
        scores[(entry['arm'],entry['round'])] = scores.get((entry['arm'],entry['round']),0) + entry['score']
    pairs = {}
    totals = dict(both=0, standard_only=0, persona_only=0, neither=0)
    for pair, table in outcomes.items():
        task = pair.split('-')[0]
        all_ids = {f['id'] for f in json.loads((HERE/'cases'/task/'faults.json').read_text(encoding='utf-8'))}
        a, b = table['standard'], table['persona']
        cells = dict(both=sorted(a & b), standard_only=sorted(a-b),
                     persona_only=sorted(b-a), neither=sorted(all_ids - (a | b)))
        for key in totals:
            totals[key] += len(cells[key])
        pairs[pair] = cells
    diff = totals['persona_only'] - totals['standard_only']
    deltas = [scores['persona',r] - scores['standard',r] for r in (1,2)]
    count = sum(totals.values())
    if diff != sum(deltas) or count != 216:
        raise ValueError('Missing or inconsistent records')
    return dict(paired_counts=totals, difference_points=round(100*diff/count,3),
                gain_per_round=deltas, target_reached=10*diff >= count and min(deltas)>0,
                details=pairs)


if __name__ == '__main__':
    data = json.loads((HERE/'results.json').read_text(encoding='utf-8'))
    report = compare(data)
    print({k:v for k,v in report.items() if k != 'details'})
    (HERE/'comparison.json').write_text(json.dumps(report,indent=2)+'\n', encoding='utf-8')
