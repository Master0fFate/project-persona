#!/usr/bin/env python3
"""Select a small regression suite for a trusted, pure Python function of one JSON input."""
import argparse
import ast
import itertools
import json
import keyword
import marshal
from pathlib import Path
import subprocess
import sys
import tempfile


def encode(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(',', ':'))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def load(source, name):
    scope = {'__name__': '_replay_subject'}
    exec(compile(source, '<subject>', 'exec') if isinstance(source, str) else source, scope)
    check(callable(scope.get(name)), f'Missing function {name}')
    return scope[name]


def controls(source, function, serialized):
    """Collect path fragments as a secondary signal. Reject unstable controls."""
    clean = load(source, function)
    expected, paths, features = [], [], {}
    for i, raw in enumerate(serialized):
        lines = []

        def trace(frame, event, arg):
            if frame.f_code.co_filename != '<subject>':
                return None
            if event == 'line':
                lines.append(frame.f_lineno)
            return trace

        case = json.loads(raw)
        sys.settrace(trace)
        try:
            value = clean(case)
        finally:
            sys.settrace(None)
        check(encode(case) == raw, f'Input {i} was modified')
        expected.append(encode(value))
        path = [0, 0, *lines, 0]
        paths.append({features.setdefault(key, len(features))
                      for key in zip(path, path[1:], path[2:])})
    again = load(ast.unparse(ast.parse(source)), function)
    for i in reversed(range(len(serialized))):
        check(encode(again(json.loads(serialized[i]))) == expected[i],
              f'Unstable or order-dependent reference at input {i}')
    return expected, paths


def risks(source, path):
    """Compile the reviewer's proposed alternative rules before running any of them."""
    if path is None:
        return []
    entries = json.loads(path.read_text(encoding='utf-8'))
    check(isinstance(entries, list) and 1 <= len(entries) <= 150, 'Use 1–150 reviewed alternatives')
    planned = []
    for i, pair in enumerate(entries):
        check(isinstance(pair, list) and len(pair) == 2 and all(isinstance(s, str) for s in pair),
              f'Risk {i} must be a pair of source strings')
        before, after = pair
        check(before and before != after and source.count(before) == 1,
              f'Risk {i} must change exactly one source location')
        changed = source.replace(before, after, 1)
        try:
            compile(changed, '<review>', 'exec')
        except SyntaxError as exc:
            raise ValueError(f'Risk {i} does not compile') from exc
        line = source.count('\n', 0, source.index(before)) + 1
        planned.append((line, f'review {i}', changed))
    return planned


REVIEW = 32


def signals(tree, function, serialized, expected, limit, proposed, quick=False, balanced=False):
    from decisions import probes
    hits = [set() for _ in serialized]
    signatures = {}
    errors = 0
    reviewed = ((line, reason, REVIEW, code) for line, reason, code in proposed)
    # Clone only our own decoded JSON. Parsing nested rows for every edit
    # dominates the cost of testing queues, orders and other lists of records.
    rows = list(map(json.loads, serialized))
    flat = all(type(row) is dict and not any(isinstance(v, (list, dict)) for v in row.values())
               for row in rows)
    if not flat:
        rows = [marshal.dumps(row, 2) for row in rows]
    unused = []
    count = 0
    automatic = probes(tree, limit, quick, balanced)
    for line, reason, importance, changed in itertools.chain(reviewed, automatic):
        count += 1
        try:
            probe = load(changed, function)
        except Exception:
            errors += 1
            if reason.startswith('review'):
                unused.append(reason)
            continue
        changed_ids = []
        for i, row in enumerate(rows):
            try:
                result = encode(probe(row.copy() if flat else marshal.loads(row)))
            except Exception:
                errors += 1
                continue
            if result != expected[i]:
                changed_ids.append(i)
        fingerprint = tuple(changed_ids)
        if not fingerprint:
            if reason.startswith('review'):
                unused.append(reason)
            continue
        # With more probes, keep rare business rules just below exact boundaries.
        if importance < REVIEW and 20 * len(fingerprint) < len(rows):
            if quick:
                importance *= 2
            elif importance == 4:
                importance += 1
        if fingerprint not in signatures or importance > signatures[fingerprint][2]:
            signatures[fingerprint] = (line, reason, importance)
    for j, (indices, (_, _, weight)) in enumerate(signatures.items()):
        for i in indices:
            hits[i].update(range(REVIEW*j, REVIEW*j + weight))
    print(f'{count} trial edits. {errors} load or call errors ignored.', file=sys.stderr)
    if unused:
        print('No changed output for ' + ', '.join(unused), file=sys.stderr)
    return hits, signatures


def checks(ids, count):
    check(isinstance(ids, list) and all(type(i) is int and 0 <= i < count for i in ids)
          and len(set(ids)) == len(ids), 'Expected distinct, in-range integer indices')


def interactions(paths, signatures, *, selective=False):
    """Break ties with pairs of effects seen on the same input. Bound the feature count."""
    active = [[] for _ in paths]
    items = signatures.items()
    if selective:
        # Common effects create many uninformative pairs. Reserve the limited
        # interaction budget for rules that distinguish a minority of inputs.
        items = ((ids, data) for ids, data in items if data[2] >= 3 and 2 * len(ids) < len(paths))
    for j, (indices, (_, _, weight)) in enumerate(items):
        if j >= 48:
            break
        if weight >= 3:
            for i in indices:
                active[i].append(j)
    return [route.union(itertools.combinations(ids, 2)) for route, ids in zip(paths, active)]


def choose(hits, paths, budget, keep):
    from selector import select
    available = [i for i in range(len(hits)) if i not in keep]

    def residual(features):
        covered = set().union(*(features[i] for i in keep))
        return [features[i] - covered for i in available]

    rest = select(residual(hits), budget - len(keep), residual(paths))
    return keep + [available[i] for i in rest]


def emit_suite(module, function, ids, serialized, expected):
    check(module.isidentifier() and not keyword.iskeyword(module), 'Invalid module name')
    print('"""Regression snapshots. Review against the approved contract before use."""')
    print(f'import json\nimport unittest\nfrom {module} import {function} as subject\n')
    print('EXAMPLES = [')
    for i in ids:
        print(f'    ({i}, {serialized[i]!r}, {expected[i]!r}),')
    print(''']


class Replay(unittest.TestCase):
    def test_examples(self):
        for index, raw, expected in EXAMPLES:
            with self.subTest(index=index):
                actual = subject(json.loads(raw))
                self.assertEqual(json.dumps(actual, sort_keys=True, allow_nan=False,
                                            separators=(',', ':')), expected)


if __name__ == '__main__':
    unittest.main()''')


def worker(args):
    source = args.module.read_text(encoding='utf-8')
    tree = ast.parse(source)
    pool = json.loads(args.pool.read_text(encoding='utf-8'))
    check(isinstance(pool, list) and 1 <= args.budget <= min(100, len(pool))
          and len(pool) <= 5000, 'Use 1–5000 inputs and a budget of 1–100 within the pool')
    serialized = list(map(encode, pool))
    check(len(set(serialized)) == len(pool), 'Remove duplicate inputs')
    checks(args.keep, len(pool))
    check(len(args.keep) <= args.budget, 'Mandatory inputs exceed budget')
    if args.audit:
        ids = json.loads(args.audit.read_text(encoding='utf-8'))
        checks(ids, len(pool))
        check(len(ids) == args.budget and set(args.keep) <= set(ids), 'Wrong size or missing mandatory input')
    proposed = risks(source, args.risks)
    expected, paths = controls(source, args.function, serialized)
    hits, signatures = signals(tree, args.function, serialized, expected, args.limit, proposed,
                               args.quick, args.balanced)
    if not args.audit:
        routes = interactions(paths, signatures, selective=not args.quick)
        ids = choose(hits, routes, args.budget, args.keep)
    covered = set().union(*(hits[i] for i in ids))
    patterns = {key // REVIEW for key in covered}
    points = sum(data[2] for data in signatures.values())
    print(f'{len(ids)} cases distinguish {len(patterns)}/{len(signatures)} observable change patterns. '
          f'Priority score {len(covered)}/{points}.',
          file=sys.stderr)
    for j, (indices, (line, reason, weight)) in enumerate(signatures.items()):
        if j not in patterns:
            print(f'Gap L{line} ({reason}), try input {indices[0]}', file=sys.stderr)
    if not signatures:
        print('No useful edits. Selection uses paths only. Check the contract manually.', file=sys.stderr)
    if args.approved_tests:
        emit_suite(args.module.stem, args.function, ids, serialized, expected)
    elif not args.audit:
        print(json.dumps(ids))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('module', type=Path)
    parser.add_argument('pool', type=Path)
    parser.add_argument('--function', default='evaluate')
    parser.add_argument('--budget', required=True, type=int)
    parser.add_argument('--keep', type=int, nargs='+', default=[])
    parser.add_argument('--audit', type=Path)
    parser.add_argument('--risks', type=Path, help='trusted JSON source replacements from a domain review')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--quick', action='store_true', help='Use a smaller set of probes for tight deadlines')
    modes.add_argument('--balanced', action='store_true',
                       help='Include rounding, quantities and priorities without generic arithmetic edits')
    parser.add_argument('--limit', type=int, default=650)
    parser.add_argument('--timeout', type=int, default=120)
    parser.add_argument('--approved-tests', action='store_true',
                        help='Emit unittest snapshots ONLY for an approved reference')
    args = parser.parse_args()
    if not 1 <= args.limit <= 2000 or args.timeout < 1:
        parser.error('Use 1–2000 edits and a positive timeout')
    if not args.function.isidentifier() or keyword.iskeyword(args.function):
        parser.error('Provide a function name')
    for key in ('module', 'pool', 'audit', 'risks'):
        if getattr(args, key):
            setattr(args, key, getattr(args, key).resolve())
    # Runs trusted code. A separate process bounds the time, not the code's permissions.
    command = """import sys, argparse, json, pathlib
sys.path.insert(0, sys.argv[1])
from replay import worker
options = json.loads(sys.argv[2])
for key in ('module', 'pool', 'audit', 'risks'):
    if options[key]:
        options[key] = pathlib.Path(options[key])
try:
    worker(argparse.Namespace(**options))
except Exception as error:
    sys.exit(f'Replay failed: {error}')
"""
    with tempfile.TemporaryDirectory(prefix='persona-replay-') as tmp:
        try:
            proc = subprocess.run([sys.executable, '-I', '-B', '-c', command,
                                   str(Path(__file__).resolve().parent), json.dumps(vars(args), default=str)],
                                  cwd=tmp, timeout=args.timeout)
        except subprocess.TimeoutExpired:
            parser.error('Time limit reached. Reduce the input pool or edits.')
        sys.exit(proc.returncode)


if __name__ == '__main__':
    main()
