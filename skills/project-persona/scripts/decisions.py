"""Generate local rule changes for regression selection on trusted Python code."""
import ast
import copy
from itertools import chain

from challenge import changes


def order_edits(tree, quick):
    """Distinguish missing, reversed and out-of-order tie breakers."""
    keys = [kw.value for call in ast.walk(tree) if isinstance(call, ast.Call)
            for kw in call.keywords if kw.arg == 'key']
    names = {key.id for key in keys if isinstance(key, ast.Name)}
    orderings = [key.body for key in keys if isinstance(key, ast.Lambda)]
    for fn in ast.walk(tree):
        if isinstance(fn, ast.FunctionDef) and fn.name in names:
            orderings.extend(stmt.value for stmt in fn.body if isinstance(stmt, ast.Return))
    for key in orderings:
        if isinstance(key, ast.Tuple) and 1 < len(key.elts) <= 12:
            for i, element in enumerate(key.elts):
                yield key, ast.Tuple(key.elts[:i] + key.elts[i+1:], ast.Load()), 'omit sort key'
                if quick:
                    continue
                if i:
                    fields = key.elts.copy()
                    fields[i-1:i+1] = reversed(fields[i-1:i+1])
                    yield key, ast.Tuple(fields, ast.Load()), 'swap sort keys'
                yield element, ast.UnaryOp(ast.USub(), element), 'reverse sort key'


def comparison_edits(node):
    """Look for valid zero values, neighboring categories and partial amounts."""
    if len(node.ops) != 1:
        return
    op, right = node.ops[0], node.comparators[0]
    if isinstance(op, (ast.Is, ast.IsNot)) and isinstance(right, ast.Constant) and right.value is None:
        missing = ast.UnaryOp(ast.Not(), node.left)
        if isinstance(op, ast.IsNot):
            missing = ast.UnaryOp(ast.Not(), missing)
        yield node, missing, 'zero as missing'
    if (isinstance(op, (ast.Eq, ast.NotEq)) and isinstance(right, ast.Constant)
            and type(right.value) is int):
        test = ast.In() if isinstance(op, ast.Eq) else ast.NotIn()
        for delta in (-1, 1):
            values = ast.Tuple([right, ast.Constant(right.value + delta)], ast.Load())
            yield node, ast.Compare(node.left, [test], [values]), 'widen equality'
    if isinstance(op, (ast.Gt, ast.GtE, ast.Lt, ast.LtE)) and not isinstance(right, ast.Constant):
        sign = ast.Gt() if isinstance(op, (ast.Gt, ast.GtE)) else ast.Lt()
        yield node, ast.Compare(node.left, [sign], [ast.Constant(0)]), 'check sign only'


def ceil_div(x, y):
    return ast.UnaryOp(ast.USub(), ast.BinOp(ast.UnaryOp(ast.USub(), x), ast.FloorDiv(), y))


def calculation_edits(node):
    """Try local rounding, wraparound, scaling and quantity mistakes."""
    x, y = node.left, node.right
    if isinstance(node.op, ast.FloorDiv):
        yield node, ceil_div(x, y), 'round up'
        half = ast.BinOp(y, ast.FloorDiv(), ast.Constant(2))
        shifted = ast.BinOp(x, ast.Add(), half)
        yield node, ast.BinOp(shifted, ast.FloorDiv(), y), 'round half up'
        if isinstance(x, ast.BinOp) and isinstance(x.op, ast.Add):
            # A common integer formula adds a rounding offset before dividing.
            quotient = ast.BinOp(x.left, ast.Div(), y)
            yield node, ast.Call(ast.Name('round', ast.Load()), [quotient], []), 'round ties to even'
    elif isinstance(node.op, ast.Mod):
        yield node, x, 'ignore wraparound'
        yield node, ast.Call(ast.Name('abs', ast.Load()), [x], []), 'unsigned distance'
        shorter = ast.BinOp(y, ast.Sub(), ast.Constant(1))
        yield node, ast.BinOp(x, ast.Mod(), shorter), 'short modulus'
    elif isinstance(node.op, ast.Mult):
        for factor in (x, y):
            if isinstance(factor, ast.Constant) and type(factor.value) is int and factor.value > 1:
                for delta in (-1, 1):
                    yield factor, ast.Constant(factor.value + delta), 'shift multiplier'
    elif isinstance(node.op, ast.Add):
        for term in (x, y):
            if isinstance(term, (ast.Name, ast.Subscript)):
                once = ast.Call(ast.Name('min', ast.Load()), [term, ast.Constant(1)], [])
                yield term, once, 'count once'


def call_edits(node):
    name = node.func.id
    if any(isinstance(arg, ast.Starred) for arg in node.args):
        return
    if name in ('min', 'max') and len(node.args) == 2 and not node.keywords:
        if not any(isinstance(arg, ast.Constant) for arg in node.args):
            for args in (node.args, node.args[::-1]):
                yield node, ast.BoolOp(ast.Or(), args), 'first available'
    if len(node.args) != 1:
        return
    arg = node.args[0]
    if name == 'abs':
        yield node, arg, 'omit absolute value'
    if name == 'sorted':
        yield node, arg, 'skip sort'
    if name == 'sum' and isinstance(arg, ast.GeneratorExp) and len(arg.generators) == 1:
        # Compare an adjustment per item with one adjustment to the total.
        loop = arg.generators[0]
        if isinstance(loop.target, ast.Name) and not loop.ifs and not loop.is_async:
            total = ast.Call(node.func, [loop.iter], [])
            yield loop.iter, ast.List([total], ast.Load()), 'aggregate first'


def alternatives(tree, quick=False):
    """Probe interactions that can survive ordinary branch and operator edits."""
    yield from order_edits(tree, quick)

    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            if not quick:
                yield from comparison_edits(node)
            for op, right in zip(node.ops, node.comparators):
                if (isinstance(op, (ast.In, ast.NotIn))
                        and isinstance(right, (ast.Tuple, ast.List, ast.Set))
                        and 1 < len(right.elts) <= 12):
                    # Dropping just one category is different from reversing membership.
                    for i in range(len(right.elts)):
                        subset = copy.copy(right)
                        subset.elts = right.elts[:i] + right.elts[i+1:]
                        yield right, subset, 'omit category'
        if isinstance(node, ast.If):
            if len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If):
                other = node.orelse[0]
                swap = ast.If(other.test, other.body, [ast.If(node.test, node.body, other.orelse)])
                yield node, swap, 'swap priorities'
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if not quick:
                yield from call_edits(node)
            if (node.func.id in ('min', 'max') and 2 <= len(node.args) <= 12
                    and not node.keywords and not any(isinstance(a, ast.Starred) for a in node.args)):
                for i in range(len(node.args)):
                    others = node.args[:i] + node.args[i+1:]
                    if len(others) == 1:
                        yield node, others[0], 'ignore limit'
                    else:
                        yield node, ast.Call(node.func, others, []), 'ignore limit'
        if not quick and isinstance(node, ast.BinOp):
            yield from calculation_edits(node)
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub)):
            # An omitted deduction can be masked by a later floor or credit.
            yield node, node.left, 'omit term'
            if isinstance(node.op, ast.Add):
                yield node, node.right, 'omit term'
        if isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name):
            yield node, ast.Assign([node.target], node.value), 'overwrite total'
            if not quick and isinstance(node.op, ast.FloorDiv):
                rounded = ceil_div(ast.Name(node.target.id, ast.Load()), node.value)
                yield node, ast.Assign([node.target], rounded), 'round up'
        if isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load):
            if isinstance(node.slice, ast.Slice):
                yield node, node.value, 'ignore slice'
        if isinstance(node, ast.Constant) and type(node.value) is bool:
            yield node, ast.Constant(not node.value), 'flip flag'


def numeric_edits(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and type(node.value) is int:
            for delta in (-1, 1):
                yield node, ast.Constant(node.value + delta), 'move constant'
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            if isinstance(node.ops[0], (ast.Lt, ast.LtE, ast.Gt, ast.GtE)):
                for delta in (ast.Add(), ast.Sub()):
                    limit = ast.BinOp(node.comparators[0], delta, ast.Constant(1))
                    moved = ast.Compare(node.left, node.ops, [limit])
                    yield node, moved, 'shift limit'


def priority(node, reason, quick=False):
    if reason == 'change comparison' and any(
            isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)) for op in node.ops):
        return 12 if quick else 6
    if quick and (reason.startswith('omit condition') or reason in ('ignore limit', 'swap priorities')):
        return 3
    if reason.startswith('omit condition') or reason in (
            'always take False branch', 'omit step', 'omit category', 'omit sort key',
            'swap sort keys', 'reverse sort key', 'ignore limit', 'swap priorities',
            'zero as missing', 'widen equality', 'round up', 'round ties to even',
            'ignore wraparound', 'unsigned distance', 'omit absolute value', 'aggregate first'):
        return 4
    if reason in ('omit term', 'check sign only', 'round half up', 'short modulus',
                  'shift multiplier', 'first available', 'skip sort'):
        return 2
    return 1


def probes(tree, limit, quick=False, balanced=False):
    """Compile each change in place. Restore the syntax tree before executing it."""
    locations = {}
    for parent in ast.walk(tree):
        for name, value in ast.iter_fields(parent):
            if isinstance(value, list):
                for i, child in enumerate(value):
                    locations[child] = (value, i)
            elif isinstance(value, ast.AST):
                locations[value] = (vars(parent), name)

    edits = chain(changes(tree), alternatives(tree, quick))
    if quick or balanced:
        edits = (edit for edit in edits if edit[2] != 'change arithmetic')
    else:
        edits = chain(edits, numeric_edits(tree))
    ordered = sorted(edits, key=lambda e: priority(e[0], e[2], quick), reverse=True)
    for old, new, reason in ordered[:limit]:
        holder, key = locations[old]
        holder[key] = ast.fix_missing_locations(ast.copy_location(copy.copy(new), old))
        try:
            code = compile(tree, '<subject>', 'exec')
        except (SyntaxError, ValueError, TypeError):
            continue
        finally:
            holder[key] = old
        yield old.lineno, reason, priority(old, reason, quick), code
