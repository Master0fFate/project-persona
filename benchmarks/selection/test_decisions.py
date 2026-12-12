"""Regression checks for the rule probes and their effect on selection."""
import ast
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'skills/project-persona/scripts'))
from decisions import probes
from replay import controls, encode, interactions, load, REVIEW, signals


class Decisions(unittest.TestCase):
    def outcomes(self, source, row):
        tree = ast.parse(source)
        before = ast.dump(tree, include_attributes=True)
        actual = {}
        for _, name, _, code in probes(tree, 650, balanced=True):
            self.assertEqual(ast.dump(tree, include_attributes=True), before)
            actual.setdefault(name, []).append(load(code, 'evaluate')(row))
        self.assertNotIn('change arithmetic', actual)
        self.assertNotIn('move constant', actual)
        return actual

    def test_rounding_and_grouping(self):
        source = """def evaluate(c):
    amount = c['units']
    amount //= 2
    return amount, (c['reading'] + 5) // 10, sum(min(3, x) for x in c['parts'])
"""
        row = dict(units=7, reading=25, parts=[2, 4])
        self.assertEqual(load(source, 'evaluate')(row), (3, 3, 5))
        values = self.outcomes(source, row)
        self.assertIn((4, 3, 5), values['round up'])
        self.assertIn((3, 2, 5), values['round ties to even'])
        self.assertIn((3, 3, 3), values['aggregate first'])

    def test_zero_wraparound_and_limits(self):
        source = """def evaluate(c):
    if c['end'] is None:
        return -1
    return (c['end'] - c['start']) % 100, max(c['a'], c['b'])
"""
        row = dict(start=98, end=0, a=2, b=7)
        self.assertEqual(load(source, 'evaluate')(row), (2, 7))
        values = self.outcomes(source, row)
        self.assertIn(-1, values['zero as missing'])
        self.assertIn((-98, 7), values['ignore wraparound'])
        self.assertIn((1, 7), values['short modulus'])
        self.assertIn((2, 2), values['first available'])

    def test_sort_priority(self):
        source = 'def evaluate(c): return sorted(c, key=lambda x: (x[0], x[1]))'
        rows = [[1, 1], [1, 2], [2, 0]]
        values = self.outcomes(source, rows)
        self.assertIn([rows[2], rows[0], rows[1]], values['swap sort keys'])
        self.assertIn([rows[1], rows[0], rows[2]], values['reverse sort key'])

    def test_nested_input_isolation_and_json_types(self):
        source = "def evaluate(c): return c['items'][0]"
        raw = [encode(dict(items=[1]))]
        edits = [(1, 'review 0', "def evaluate(c): c['items'].pop()"),
                 (1, 'review 1', source.replace("c['items'][0]", "bool(c['items'][0])"))]
        _, signatures = signals(ast.parse(source), 'evaluate', raw, ['1'], 1, edits, balanced=True)
        self.assertEqual(signatures[(0,)][1], 'review 0')
        # A mutation that raises after consuming an input must leave the next trial intact.
        edits[0] = (1, 'review 0', "def evaluate(c): c['items'].pop(); raise ValueError")
        _, signatures = signals(ast.parse(source), 'evaluate', raw, ['1'], 1, edits, balanced=True)
        self.assertEqual(signatures[(0,)][1], 'review 1')

    def test_isolated_edits(self):
        source = """def evaluate(c):
    charge = c['units'] + c['fee']
    if c['status'] in ('new', 'repeat'):
        charge = min(charge, 10, c['cap'])
    elif c['vip']:
        charge = 0
    return charge
"""
        tree = ast.parse(source)
        before = ast.dump(tree, include_attributes=True)
        row = dict(units=9, fee=3, status='repeat', vip=True, cap=11)
        expected = load(source, 'evaluate')(row)
        self.assertEqual(expected, 10)
        values = {}
        for _, name, _, code in probes(tree, 300, quick=True):
            self.assertEqual(ast.dump(tree, include_attributes=True), before)
            values.setdefault(name, []).append(load(code, 'evaluate')(row))
        self.assertIn(0, values['omit category'])
        self.assertIn(0, values['swap priorities'])
        self.assertIn(9, values['omit term'])
        self.assertIn(11, values['ignore limit'])
        self.assertNotIn('move constant', values)
        self.assertEqual(len(list(probes(tree, 1))), 1)

    def test_break_a_tie(self):
        source = """def rank(row):
    return row[0], row[1]
def evaluate(c):
    return sorted(c, key=rank)
"""
        tied = [[3, 5], [3, 2]]
        distinct = [[1, 5], [3, 2]]
        results = [load(code, 'evaluate') for _, name, _, code in probes(ast.parse(source), 50)
                   if name == 'omit sort key']
        self.assertEqual(len(results), 2)
        self.assertEqual(results[1](tied), tied)
        self.assertEqual(results[1](distinct), distinct)
        self.assertEqual(load(source, 'evaluate')(tied), tied[::-1])

    def test_review_owns_duplicate_effect(self):
        code = 'def evaluate(c): return c["n"] >= 20'
        raw = [encode({'n': n}) for n in range(50)]
        expected, paths = controls(code, 'evaluate', raw)
        edit = code.replace('>=', '>')
        hits, patterns = signals(ast.parse(code), 'evaluate', raw, expected, 20,
                                 [(1, 'review 0', edit)], quick=True)
        self.assertEqual(patterns[(20,)], (1, 'review 0', REVIEW))
        self.assertEqual(len(hits[20] - hits[21]), REVIEW)
        self.assertEqual(json.loads(expected[20]), True)
        self.assertEqual(len(interactions(paths, patterns)), len(raw))

    def test_interactions_are_secondary(self):
        paths = [{5}, {5}, set()]
        patterns = {(0, 1): (1, 'A', 4), (0, 2): (2, 'B', 4)}
        self.assertEqual(interactions(paths, patterns), [{5, (0, 1)}, {5}, set()])
        self.assertEqual(paths[0], {5})

    def test_selective_interactions(self):
        patterns = {(0, 1, 2, 3): (1, 'common', 4), (0,): (2, 'weak', 1),
                    (0, 1): (3, 'a', 4), (0, 2): (4, 'b', 6)}
        paths = [set() for _ in range(6)]
        result = interactions(paths, patterns, selective=True)
        self.assertEqual(result, [{(0, 1)}, set(), set(), set(), set(), set()])
