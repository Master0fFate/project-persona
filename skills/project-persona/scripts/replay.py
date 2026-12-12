#!/usr/bin/env python3
"""Select a small regression suite for a trusted, pure Python function of one JSON input."""
import argparse
import ast
import copy
import itertools
import json
import keyword
from pathlib import Path
import subprocess
import sys
import tempfile


def encode(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(',', ':'))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def extra_edits(tree):
    """Probe boundary shifts, defaults, dropped updates and precedence."""
    def edit(node, replacement):
        changed = copy.deepcopy(tree, {id(node): replacement})
        return ast.unparse(ast.fix_missing_locations(changed))

    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and type(node.value) is int:
            for delta in (-1, 1):
                yield node.lineno, 'move constant', edit(node, ast.Constant(node.value + delta))
        elif isinstance(node, ast.Constant) and type(node.value) is bool:
            yield node.lineno, 'flip flag', edit(node, ast.Constant(not node.value))
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            yield node.lineno, 'skip assignment', edit(node, ast.Pass())
        elif isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load):
            if isinstance(node.slice, ast.Slice):
                yield node.lineno, 'ignore slice', edit(node, node.value)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in ('min', 'max') and len(node.args) == 2:
                for value in node.args:
                    yield node.lineno, 'ignore limit', edit(node, value)
        if isinstance(node, ast.If):
            if len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If):
                other = node.orelse[0]
                swap = ast.If(other.test, other.body, [ast.If(node.test, node.body, other.orelse)])
                yield node.lineno, 'swap priorities', edit(node, swap)
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            if isinstance(node.ops[0], (ast.Lt, ast.LtE, ast.Gt, ast.GtE)):
                for delta in (ast.Add(), ast.Sub()):
                    limit = ast.BinOp(node.comparators[0], delta, ast.Constant(1))
                    moved = ast.Compare(node.left, node.ops, [limit])
                    yield node.lineno, 'shift limit', edit(node, moved)


def load(source, name):
    scope = {'__name__': '_replay_subject'}
    exec(compile(source, '<subject>', 'exec'), scope)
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


def signals(tree, function, serialized, expected, limit):
    from challenge import variants
    hits = [set() for _ in serialized]
    signatures = {}
    seen = set()
    errors = 0
    streams = itertools.zip_longest(variants(tree), extra_edits(tree))
    for edit in itertools.chain.from_iterable(streams):
        if len(seen) >= limit:
            break
        if not edit or edit[2] in seen:
            continue
        line, reason, changed = edit
        seen.add(changed)
        try:
            probe = load(changed, function)
        except Exception:
            errors += 1
            continue
        changed_ids = []
        for i, raw in enumerate(serialized):
            try:
                result = encode(probe(json.loads(raw)))
            except Exception:
                errors += 1
                continue
            if result != expected[i]:
                changed_ids.append(i)
        fingerprint = tuple(changed_ids)
        if fingerprint and fingerprint not in signatures:
            for i in changed_ids:
                hits[i].add(len(signatures))
            signatures[fingerprint] = (line, reason)
    print(f'{len(seen)} trial edits. {errors} load or call errors ignored.', file=sys.stderr)
    return hits, signatures


def checks(ids, count):
    check(isinstance(ids, list) and all(type(i) is int and 0 <= i < count for i in ids)
          and len(set(ids)) == len(ids), 'Expected distinct, in-range integer indices')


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
    expected, paths = controls(source, args.function, serialized)
    hits, signatures = signals(tree, args.function, serialized, expected, args.limit)
    if not args.audit:
        ids = choose(hits, paths, args.budget, args.keep)
    covered = set().union(*(hits[i] for i in ids))
    print(f'{len(ids)} cases distinguish {len(covered)}/{len(signatures)} observable change patterns.',
          file=sys.stderr)
    for j, (indices, (line, reason)) in enumerate(signatures.items()):
        if j not in covered:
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
    parser.add_argument('--limit', type=int, default=400)
    parser.add_argument('--timeout', type=int, default=90)
    parser.add_argument('--approved-tests', action='store_true',
                        help='Emit unittest snapshots ONLY for an approved reference')
    args = parser.parse_args()
    if not 1 <= args.limit <= 2000 or args.timeout < 1:
        parser.error('Use 1–2000 edits and a positive timeout')
    if not args.function.isidentifier() or keyword.iskeyword(args.function):
        parser.error('Provide a function name')
    for key in ('module', 'pool', 'audit'):
        if getattr(args, key):
            setattr(args, key, getattr(args, key).resolve())
    # Runs trusted code. A separate process bounds the time, not the code's permissions.
    command = """import sys, argparse, json, pathlib
sys.path.insert(0, sys.argv[1])
from replay import worker
options = json.loads(sys.argv[2])
for key in ('module', 'pool', 'audit'):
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
