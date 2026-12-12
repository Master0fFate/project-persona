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
