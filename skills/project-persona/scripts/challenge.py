#!/usr/bin/env python3
"""Check if a unittest suite notices small changes in a trusted, pure Python module."""
import argparse
import ast
import copy
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile

# Run each copy in its own interpreter. Loading a broken module never counts as a detection.
RUN = """
import importlib, json, os, sys, unittest
sys.path.insert(0, os.getcwd())
module = importlib.import_module('_persona_tests')
suite = unittest.defaultTestLoader.loadTestsFromModule(module)
class Result(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.started, self.passed, self.failed, self.errored_ids = set(), set(), set(), set()
    def startTest(self, test):
        super().startTest(test)
        self.started.add(test.id())
    def addSuccess(self, test):
        self.passed.add(test.id())
    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.failed.add(test.id())
    def addError(self, test, err):
        super().addError(test, err)
        self.errored_ids.add(test.id())
    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err:
            target = self.failed if isinstance(err[1], test.failureException) else self.errored_ids
            target.add(test.id())
r = Result()
suite.run(r)
print('\\nRESULT', json.dumps([r.wasSuccessful(), sorted(r.started), sorted(r.passed), sorted(r.failed), sorted(r.errored_ids)]))
"""


def changes(tree):
    """Offer one local edit per site before trying further edits at the same site."""
    compares = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt,
                ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.In: ast.NotIn, ast.NotIn: ast.In,
                ast.Is: ast.IsNot, ast.IsNot: ast.Is}
    arithmetic = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Add,
                  ast.FloorDiv: ast.Mult, ast.Mod: ast.FloorDiv}
    choices = []
    for node in ast.walk(tree):
        edits = []
        if isinstance(node, ast.Compare):
            for i, op in enumerate(node.ops):
                if type(op) in compares:
                    ops = node.ops.copy()
                    ops[i] = compares[type(op)]()
                    edits.append(('ops', ops, 'change comparison'))
        elif isinstance(node, ast.BoolOp):
            edits.append(('op', ast.Or() if isinstance(node.op, ast.And) else ast.And(), 'swap and/or'))
            for i in range(len(node.values)):
                remaining = node.values[:i] + node.values[i+1:]
                new = remaining[0] if len(remaining) == 1 else ast.BoolOp(node.op, remaining)
                edits.append((None, new, f'omit condition {i+1}'))
        elif isinstance(node, (ast.If, ast.IfExp)):
            for val in (False, True):
                edits.append(('test', ast.Constant(val), f'always take {val} branch'))
        elif isinstance(node, (ast.BinOp, ast.AugAssign)) and type(node.op) in arithmetic:
            edits.append(('op', arithmetic[type(node.op)](), 'change arithmetic'))
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            edits.append((None, node.operand, 'remove not'))
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            pairs = {'min':'max', 'max':'min', 'any':'all', 'all':'any', 'set':'list'}
            if node.func.id in pairs:
                edits.append(('func', ast.Name(pairs[node.func.id], ast.Load()), 'change reducer'))
        elif isinstance(node, ast.For):
            materialized = ast.Call(ast.Name('list', ast.Load()), [node.iter], [])
            edits.append(('iter', ast.Call(ast.Name('reversed', ast.Load()), [materialized], []), 'reverse input'))
            edits.append(('iter', ast.BinOp(materialized, ast.Mult(), ast.Constant(2)), 'repeat input'))
        elif isinstance(node, (ast.Continue, ast.Break, ast.Expr)):
            if not isinstance(node, ast.Expr) or isinstance(node.value, ast.Call):
                edits.append((None, ast.Pass(), 'omit step'))
        elif isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Store):
            edits.append(('slice', ast.Constant(0), 'collapse keys'))
        if isinstance(node, ast.AugAssign):
            edits.append((None, ast.Pass(), 'omit step'))
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and isinstance(node.ops[0], (ast.Eq, ast.NotEq)):
            # Normalization can merge identifiers that the contract distinguishes.
            if isinstance(node.left, (ast.Subscript, ast.Name)) and isinstance(node.comparators[0], (ast.Subscript, ast.Name)):
                def folded(expr):
                    return ast.Call(ast.Attribute(expr, 'casefold', ast.Load()), [], [])
                normalized = ast.Compare(folded(node.left), node.ops, [folded(node.comparators[0])])
                typed = [ast.Call(ast.Name('isinstance', ast.Load()), [v, ast.Name('str', ast.Load())], [])
                         for v in (node.left, node.comparators[0])]
                edits.append((None, ast.IfExp(ast.BoolOp(ast.And(), typed), normalized, node),
                              'compare strings without case'))
        if edits:
            choices.append([(node, *e) for e in edits])
    for column in itertools.zip_longest(*choices):
        for entry in column:
            if not entry:
                continue
            node, field, value, reason = entry
            replacement = copy.copy(node) if field else value
            if field:
                setattr(replacement, field, value)
            yield node, replacement, reason


def variants(tree):
    for node, replacement, reason in changes(tree):
        changed = copy.deepcopy(tree, {id(node): replacement})
        code = ast.unparse(ast.fix_missing_locations(changed))
        try:
            compile(code, '<variant>', 'exec')
        except (SyntaxError, ValueError):
            continue
        yield node.lineno, reason, code


def trial(filename, source, tests, timeout, fixtures):
    with tempfile.TemporaryDirectory(prefix='persona-check-') as name:
        tmp = Path(name)
        (tmp / filename).write_text(source, encoding='utf-8')
        (tmp / '_persona_tests.py').write_text(tests, encoding='utf-8')
        for path, data in fixtures.items():
            (tmp / path).write_bytes(data)
        try:
            proc = subprocess.run([sys.executable, '-I', '-B', '-c', RUN], cwd=tmp,
                                  capture_output=True, timeout=timeout, text=True)
        except subprocess.TimeoutExpired:
            return None
        if proc.returncode or '\nRESULT ' not in proc.stdout:
            return None
        return json.loads(proc.stdout.rsplit('\nRESULT ', 1)[1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('module', type=Path)
    parser.add_argument('suite', type=Path)
    parser.add_argument('--limit', type=int, default=80)
    parser.add_argument('--timeout', type=float, default=4.0)
    parser.add_argument('--fixtures', type=Path, nargs='+', default=[],
                        help='local JSON files the test loads beside its module')
    args = parser.parse_args()
    fixtures = {}
    for path in args.fixtures:
        if path.suffix.lower() != '.json' or path.name in fixtures or not path.is_file():
            parser.error('Supply existing JSON fixtures with distinct filenames')
        fixtures[path.name] = path.read_bytes()
    if sys.version_info < (3, 9):
        parser.error('Python 3.9 or later is required')
    if args.limit < 1 or not 0 < args.timeout < float('inf') or args.module.stem == '_persona_tests' or args.module.suffix != '.py' or not args.module.stem.isidentifier():
        parser.error('use a single .py module and positive limits')
    source, tests = (p.read_text(encoding='utf-8') for p in (args.module, args.suite))
    tree = ast.parse(source)
    def run(code):
        return trial(args.module.name, code, tests, args.timeout, fixtures)
    original = run(source)
    if not original or not original[0] or not original[2]:
        parser.error('no clean passing tests. Run unittest directly and check imports or timeouts')
    if run(ast.unparse(tree)) != original:
        parser.error('rewritten control differs. Check test order, nondeterminism and source sensitivity')
    tried = caught = unknown = 0
    for line, reason, code in itertools.islice(variants(tree), args.limit):
        tried += 1
        result = run(code)
        if not result or sorted(original[1]) != sorted(result[1]):
            unknown += 1
        elif result[4]:
            unknown += 1
            print(f'Test error L{line} ({reason})  {", ".join(result[4][:3])}')
        elif set(result[3]) & set(original[2]):
            caught += 1
        elif result == original:
            print(f'Unchallenged L{line} ({reason})  {source.splitlines()[line-1].strip()[:100]}')
        else:
            unknown += 1
    print(f'{len(original[2])} passing tests. {tried} trial edits. {caught} detected, '
          f'{tried - caught - unknown} unchallenged, {unknown} inconclusive.')
    print('An unchallenged edit may be equivalent or outside the contract. Check it before adding a test.')


if __name__ == '__main__':
    main()
