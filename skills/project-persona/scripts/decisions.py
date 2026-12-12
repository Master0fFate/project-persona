"""Generate local rule changes for regression selection on trusted Python code."""
import ast
import copy
from itertools import chain

from challenge import changes


def alternatives(tree):
    """Probe interactions that can survive ordinary branch and operator edits."""
    # A tuple used as a sort key can hide a mistake in its second or later field.
    keys = [kw.value for call in ast.walk(tree) if isinstance(call, ast.Call)
            for kw in call.keywords if kw.arg == 'key']
    names = {key.id for key in keys if isinstance(key, ast.Name)}
    orderings = [key.body for key in keys if isinstance(key, ast.Lambda)]
    for fn in ast.walk(tree):
        if isinstance(fn, ast.FunctionDef) and fn.name in names:
            orderings.extend(stmt.value for stmt in fn.body if isinstance(stmt, ast.Return))
    for key in orderings:
        if isinstance(key, ast.Tuple) and 1 < len(key.elts) <= 12:
            for i in range(len(key.elts)):
                yield key, ast.Tuple(key.elts[:i] + key.elts[i+1:], ast.Load()), 'omit sort key'

    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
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
            if (node.func.id in ('min', 'max') and 2 <= len(node.args) <= 12
                    and not node.keywords and not any(isinstance(a, ast.Starred) for a in node.args)):
                for i in range(len(node.args)):
                    others = node.args[:i] + node.args[i+1:]
                    if len(others) == 1:
                        yield node, others[0], 'ignore limit'
                    else:
                        yield node, ast.Call(node.func, others, []), 'ignore limit'
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub)):
            # An omitted deduction can be masked by a later floor or credit.
            yield node, node.left, 'omit term'
            if isinstance(node.op, ast.Add):
                yield node, node.right, 'omit term'
        if isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name):
            yield node, ast.Assign([node.target], node.value), 'overwrite total'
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


def priority(node, reason):
    if reason == 'change comparison' and any(
            isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)) for op in node.ops):
        return 12
    if reason in ('always take False branch', 'omit step', 'omit category', 'omit sort key'):
        return 4
    if reason.startswith('omit condition') or reason in ('ignore limit', 'swap priorities'):
        return 3
    if reason == 'omit term':
        return 2
    return 1


def probes(tree, limit, quick=False):
    """Compile each change in place. Restore the syntax tree before executing it."""
    locations = {}
    for parent in ast.walk(tree):
        for name, value in ast.iter_fields(parent):
            if isinstance(value, list):
                for i, child in enumerate(value):
                    locations[child] = (value, i)
            elif isinstance(value, ast.AST):
                locations[value] = (vars(parent), name)

    edits = chain(changes(tree), alternatives(tree))
    if quick:
        edits = (edit for edit in edits if edit[2] != 'change arithmetic')
    else:
        edits = chain(edits, numeric_edits(tree))
    ordered = sorted(edits, key=lambda e: priority(e[0], e[2]), reverse=True)
    for old, new, reason in ordered[:limit]:
        holder, key = locations[old]
        holder[key] = ast.fix_missing_locations(ast.copy_location(copy.copy(new), old))
        try:
            code = compile(tree, '<subject>', 'exec')
        except (SyntaxError, ValueError, TypeError):
            continue
        finally:
            holder[key] = old
        yield old.lineno, reason, priority(old, reason), code
