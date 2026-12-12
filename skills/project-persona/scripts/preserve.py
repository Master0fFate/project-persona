#!/usr/bin/env python3
"""Build a compact reviewable snapshot from an approved Python function and a flat domain."""
import argparse
import ast
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

from replay import check, controls, encode, signals


def candidates(domain, tree, seeds, limit):
    """Alternate interior values with legal neighbors of literal thresholds."""
    check(isinstance(domain, dict) and 1 <= len(domain) <= 48, 'Use 1–48 fields')
    rng = random.Random(37)
    numbers = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)
               and type(n.value) is int}
    edges, accepts, draws = {}, {}, {}
    for key, rule in domain.items():
        check(key.strip(), 'Empty field name')
        if isinstance(rule, list):
            check(rule and all(type(v) in (str, bool, int, type(None)) for v in rule)
                  and len(set(map(encode, rule))) == len(rule), f'Invalid choices for {key}')
            edges[key] = rule
            legal = set(map(encode, rule))
            accepts[key] = lambda v, legal=legal: encode(v) in legal
            draws[key] = lambda rule=rule: rng.choice(rule)
        else:
            check(isinstance(rule, dict) and set(rule) == {'min', 'max'}
                  and all(type(v) is int for v in rule.values())
                  and rule['min'] <= rule['max'], f'Bad range for {key}')
            lo, hi = rule['min'], rule['max']
            points = numbers | {lo, hi, 0, (lo+hi)//2}
            edges[key] = sorted({v + d for v in points for d in (-1, 0, 1) if lo <= v+d <= hi})
            accepts[key] = lambda v, a=lo, b=hi: type(v) is int and a <= v <= b
            draws[key] = lambda a=lo, b=hi: rng.randint(a, b)
    check(isinstance(seeds, list) and len(seeds) <= limit, 'Too many mandatory examples')
    for item in seeds:
        check(isinstance(item, dict) and item.keys() == domain.keys() and
              all(accepts[k](v) for k,v in item.items()), 'Invalid mandatory example')
    result = dict.fromkeys(map(encode, seeds))
    check(len(result) == len(seeds), 'Duplicate mandatory example')
    size = 1
    for rule in domain.values():
        size *= len(rule) if isinstance(rule, list) else rule['max'] - rule['min'] + 1
        if size > limit:
            break
    if size <= limit:
        values = [r if isinstance(r, list) else range(r['min'], r['max']+1)
                  for r in domain.values()]
        for row in itertools.product(*values):
            result[encode(dict(zip(domain, row)))] = None
    else:
        for i in range(4*limit):
            if len(result) == limit:
                break
            example = {k: (rng.choice(edges[k]) if rng.random() < 0.75 else draws[k]())
                       for k in domain}
            result[encode(example)] = None
    return list(result), edges


def reduce_cases(serialized, expected, hits, paths, required, edges, max_bytes, max_cases):
    """Retain required cases, then distinct changes, paths and boundary values."""
    lines = ['  [' + a + ',' + b + ']' for a, b in zip(serialized, expected)]
    costs = [len(line.encode('ascii'))+2 for line in lines]
    available = max_bytes - 3
    special = {(k,encode(v)) for k,values in edges.items() for v in values}
    seen = {}
    primary, secondary, tertiary = [], [], []
    for raw, changes, route in zip(serialized, hits, paths):
        primary.append(sum(1 << x for x in changes))
        secondary.append(sum(1 << x for x in route))
        tags = [(k, encode(v)) for k,v in json.loads(raw).items()]
        tertiary.append(sum(1 << seen.setdefault(tag,len(seen)) for tag in tags if tag in special))
    chosen, active = [], dict.fromkeys(range(len(lines)))
    covered = visited = shown = 0
    while active and len(chosen) < max_cases:
        if len(chosen) < required:
            best = len(chosen)
            check(costs[best] <= available, 'Mandatory cases exceed space limit')
        else:
            best = None
            high = (-1,)
            for i in active:
                if costs[i] > available:
                    continue
                rank = ((primary[i] & ~covered).bit_count(), (secondary[i] & ~visited).bit_count(),
                        (tertiary[i] & ~shown).bit_count())
                if rank > high:
                    best, high = i, rank
            if best is None:
                break
        chosen.append(best)
        del active[best]
        available -= costs[best]
        covered |= primary[best]
        visited |= secondary[best]
        shown |= tertiary[best]
    check(chosen and len(chosen) >= required, 'Insufficient space or case budget')
    print(f'{len(chosen)} examples from {len(serialized)} candidates. '
          f'{covered.bit_count()} of {set().union(*hits).__len__()} priority points.', file=sys.stderr)
    return '[\n' + ',\n'.join(lines[i] for i in chosen) + '\n]'


def collect(args):
    source = args.module.read_text(encoding='utf-8')
    tree = ast.parse(source)
    domain = json.loads(args.domain.read_text(encoding='utf-8'))
    seeds = json.loads(args.keep.read_text(encoding='utf-8')) if args.keep else []
    serialized, edges = candidates(domain, tree, seeds, args.samples)
    expected, paths = controls(source, args.function, serialized)
    hits, _ = signals(tree, args.function, serialized, expected, args.limit, [])
    print(reduce_cases(serialized, expected, hits, paths, len(seeds), edges, args.max_bytes, args.count))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('module', type=Path)
    parser.add_argument('domain', type=Path)
    parser.add_argument('--approved', action='store_true', required=True,
                        help='The baseline is approved for preservation')
    parser.add_argument('--keep', type=Path, help='JSON array of known examples to include first')
    parser.add_argument('--function', default='evaluate')
    parser.add_argument('--samples', type=int, default=3200)
    parser.add_argument('--count', type=int, default=320)
    parser.add_argument('--limit', type=int, default=480)
    parser.add_argument('--max-bytes', type=int, default=240000)
    parser.add_argument('--timeout', type=int, default=120)
    args = parser.parse_args()
    if not (1 <= args.samples <= 10000 and 1 <= args.count <= 2000 and 1 <= args.limit <= 2000
            and args.max_bytes >= 8 and 1 <= args.timeout <= 3600 and args.function.isidentifier()):
        parser.error('Invalid function name or limits. Check preserve.md')
    for key in ('module','domain','keep'):
        if getattr(args, key):
            setattr(args, key, getattr(args, key).resolve())
    command = """import argparse, json, pathlib, sys
sys.path.insert(0,sys.argv[1])
from preserve import collect
options = json.loads(sys.argv[2])
for key in ('module','domain','keep'):
    if options[key]:
        options[key] = pathlib.Path(options[key])
try:
    collect(argparse.Namespace(**options))
except Exception as error:
    sys.exit(f'Preservation failed: {error}')
"""
    with tempfile.TemporaryDirectory(prefix='persona-preserve-') as tmp:
        try:
            result = subprocess.run([sys.executable, '-I', '-B', '-c', command,
                                     str(Path(__file__).resolve().parent), json.dumps(vars(args), default=str)],
                                    timeout=args.timeout, cwd=tmp, capture_output=True, text=True)
        except subprocess.TimeoutExpired:
            parser.error('Time limit reached. Reduce the number of candidates or edits.')
        sys.stderr.write(result.stderr)
        if result.returncode:
            sys.exit(result.returncode)
        try:
            data = json.loads(result.stdout)
        except ValueError:
            parser.error('Unexpected output. Check that the module is pure.')
        if not isinstance(data, list) or not data or len(result.stdout.encode('ascii')) > args.max_bytes:
            parser.error('Invalid or over-budget snapshot')
        sys.stdout.write(result.stdout)


if __name__ == '__main__':
    main()
