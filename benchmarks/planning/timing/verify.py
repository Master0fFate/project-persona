"""Recompute the reported times from receipts, verify file hashes and check all legal pairs."""
import json
from hashlib import sha256
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from score import score

CASES = ['classroom_editor','field_inspections','hotel_reservations','media_player']


def verify(round_number):
    by_group = {'baseline': [], 'persona': []}
    qualified = True
    for i, slug in enumerate(CASES):
        spec = json.loads((HERE.parent/'cases'/f'{slug}.json').read_text())
        standard_first = (i + round_number) % 2 == 1
        for j, condition in enumerate(('baseline', 'persona') if standard_first else ('persona', 'baseline')):
            folder = HERE/'submissions'/f't{i+1+4*(round_number-1)}{j+1}'
            receipt = json.loads((folder/'receipt.json').read_text())
            plan = folder/'plan.json'
            if sha256(plan.read_bytes()).hexdigest() != receipt['sha256']:
                raise ValueError(f'Plan hash mismatch in {folder.name}')
            elapsed = (receipt['end_ns'] - receipt['start_ns']) / 1e9
            if elapsed <= 0 or round(elapsed, 3) != receipt['seconds']:
                raise ValueError(f'Timing mismatch in {folder.name}')
            counts = score(spec, plan)
            ok = counts['valid'] == counts['submitted'] == counts['budget'] and counts['missed'] == 0
            qualified = qualified and ok
            by_group[condition].append(dict(task=slug, id=folder.name, seconds=elapsed,
                                            passed=ok, **counts))
    return summarize(by_group, qualified)


def summarize(by_group, qualified):
    summary = {}
    for group, rows in by_group.items():
        durations = [item['seconds'] for item in rows]
        summary[group] = dict(seconds=round(sum(durations), 3),
                              median=round(median(durations), 3),
                              **{k:sum(item[k] for item in rows) for k in ('budget','valid','possible','covered')})
    a, b = [summary[g]['seconds'] for g in ('baseline', 'persona')]
    return dict(passed=qualified, speed_ratio=round(a/b,3) if qualified else None,
                reduction_percent=round((1-b/a)*100,2) if qualified else None,
                summary=summary, observations=by_group)


def combined():
    rounds = [verify(1), verify(2)]
    if json.loads((HERE/'first-run.json').read_text()) != rounds[0]:
        raise ValueError('First-round receipts no longer match their archive')
    paired = {g: rounds[0]['observations'][g] + rounds[1]['observations'][g]
              for g in ('baseline', 'persona')}
    data = summarize(paired, all(r['passed'] for r in rounds))
    data['rounds'] = [{k:v for k,v in r.items() if k != 'observations'} for r in rounds]
    return data


if __name__ == '__main__':
    data = combined()
    (HERE/'results.json').write_text(json.dumps(data, indent=2)+'\n')
    print(json.dumps({k:v for k,v in data.items() if k != 'observations'},indent=2))
