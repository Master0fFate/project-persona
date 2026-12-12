#!/usr/bin/env python3
"""Select a fixed budget of legal test configurations. Uses Python 3.10+."""
import argparse
import itertools
import json
import math
from pathlib import Path
import random
import sys


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def problem(data):
    require(isinstance(data, dict), 'Expected a JSON object')
    unknown = set(data) - {'task', 'factors', 'exclude', 'required', 'budget'}
    require(not unknown, f'Unknown keys {sorted(unknown)}')
    factors, budget = data.get('factors'), data.get('budget')
    require(isinstance(factors, dict) and 2 <= len(factors) <= 12, 'Use 2 to 12 factors')
    require(type(budget) is int and 1 <= budget <= 100, 'Use a budget from 1 to 100')
    for key, values in factors.items():
        require(key.strip() and isinstance(values, list) and values and
                all(isinstance(v, str) and v.strip() for v in values) and
                len(values) == len(set(values)), f'Use distinct nonempty strings for {key}')
    require(math.prod(map(len, factors.values())) <= 20000, 'Split this model into smaller tasks (20,000 combinations maximum)')
    keys = list(factors)

    def convert(item, full):
        require(isinstance(item, dict) and item and
                all(k in factors and v in factors[k] for k, v in item.items()),
                f'Unknown or missing factor or value in {item!r}')
        if full:
            require(item.keys() == factors.keys(), 'Required rows must specify every factor')
        return tuple((keys.index(k), v) for k, v in item.items())

    rules, pinned = data.get('exclude', []), data.get('required', [])
    require(isinstance(rules, list) and isinstance(pinned, list), 'exclude and required must be lists')
    excluded = [convert(rule, False) for rule in rules]
    rows = [row for row in itertools.product(*factors.values())
            if not any(all(row[i] == v for i, v in rule) for rule in excluded)]
    require(len(rows) >= budget, f'Only {len(rows)} distinct valid rows exist. Reduce budget or check constraints.')
    for i, key in enumerate(keys):
        missing = set(factors[key]) - {r[i] for r in rows}
        require(not missing, f'Unreachable {key} values {sorted(missing)}')
    locked = []
    for row in pinned:
        convert(row, True)
        values = tuple(row[k] for k in keys)
        require(values in rows, f'Required row is excluded {row!r}')
        locked.append(rows.index(values))
    require(len(set(locked)) == len(locked) <= budget, 'Duplicate or excessive required rows')
    return keys, rows, locked, budget


def encode(rows):
    pairs, masks = {}, []
    for row in rows:
        mask = 0
        for pair in itertools.combinations(enumerate(row), 2):
            mask |= 1 << pairs.setdefault(pair, len(pairs))
        masks.append(mask)
    return list(pairs), masks


def union(masks, plan):
    covered = 0
    for i in plan:
        covered |= masks[i]
    return covered


def optimize(masks, locked, budget, seed, rounds):
    """Use greedy coverage, then exchange rows while keeping mandatory examples."""
    rng = random.Random(seed)
    all_rows = list(range(len(masks)))
    target = min(union(masks, all_rows).bit_count(), budget * masks[0].bit_count())
    best, high = [], -1
    free = len(locked)
    for _ in range(rounds):
        rng.shuffle(all_rows)
        chosen = locked.copy()
        remaining = dict.fromkeys(i for i in all_rows if i not in locked)
        covered = union(masks, chosen)
        while len(chosen) < budget:
            i = max(remaining, key=lambda a: (masks[a] & ~covered).bit_count())
            chosen.append(i)
            del remaining[i]
            covered |= masks[i]
        value = covered.bit_count()
        if value > high:
            best, high = chosen.copy(), value
        if high == target or budget == free or not remaining:
            break
        # A temporary loss can escape a local maximum. Keep the best valid plan.
        selected = set(chosen)
        steps = min(30000, 1600 * budget)
        for step in range(steps):
            at = rng.randrange(free, budget)
            new = rng.randrange(len(masks))
            if new in selected:
                continue
            old = chosen[at]
            chosen[at] = new
            score = union(masks, chosen).bit_count()
            temp = 1.8 * (0.03 ** (step / steps))
            if score >= value or rng.random() < math.exp((score - value) / temp):
                selected.remove(old)
                selected.add(new)
                value = score
                if score > high:
                    best, high = chosen.copy(), score
                    if high == target:
                        return best
            else:
                chosen[at] = old
    return best


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('spec', type=Path)
    parser.add_argument('--seed', type=int, default=17)
    parser.add_argument('--rounds', type=int, default=6)
    parser.add_argument('--audit', type=Path, help='check an existing JSON array instead of generating one')
    args = parser.parse_args()
    require(1 <= args.rounds <= 50, 'Use 1 to 50 rounds')
    keys, rows, locked, budget = problem(json.loads(args.spec.read_text(encoding='utf-8')))
    pairs, masks = encode(rows)
    if args.audit:
        submitted = json.loads(args.audit.read_text(encoding='utf-8'))
        require(isinstance(submitted, list) and len(submitted) == budget, 'Wrong row count')
        plan = []
        for obj in submitted:
            require(isinstance(obj, dict) and set(obj) == set(keys), 'Wrong factor names')
            row = tuple(obj[k] for k in keys)
            require(row in rows, f'Invalid configuration {row}')
            plan.append(rows.index(row))
        require(len(set(plan)) == budget and set(locked).issubset(plan), 'Repeated or missing required rows')
    else:
        plan = optimize(masks, locked, budget, args.seed, args.rounds)
        print(json.dumps([dict(zip(keys, rows[i])) for i in plan], ensure_ascii=False, indent=2))
    hits = union(masks, plan)
    print(f'{len(plan)} valid rows. {hits.bit_count()}/{len(pairs)} feasible pairs covered.', file=sys.stderr)
    gaps = [p for i, p in enumerate(pairs) if not hits & (1 << i)]
    for pair in gaps[:8]:
        print('Missing', ' + '.join(f'{keys[i]}={v}' for i, v in pair), file=sys.stderr)
    if len(gaps) > 8:
        print(f'{len(gaps)-8} further pairs missing.', file=sys.stderr)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(f'Matrix error: {exc}')
