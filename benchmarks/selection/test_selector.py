"""Run from selection with python3 -m unittest -v."""

from collections import Counter
from fractions import Fraction
from itertools import combinations
from random import Random
from unittest import TestCase

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/project-persona/scripts"))
from selector import select


def evaluate(rows, paths=None):
    counts = Counter(x for group in rows for x in group)
    weights = {x: Fraction(1, count) for x, count in counts.items()}

    def score(picks):
        covered = set().union(*(rows[i] for i in picks))
        extra = set().union(*(paths[i] for i in picks)) if paths else set()
        return len(covered), len(extra), sum(weights[x] for x in covered)

    return score


def greedy(n, k, score):
    chosen = []
    for _ in range(k):
        available = (i for i in range(n) if i not in chosen)
        chosen.append(max(available, key=lambda i: score(chosen + [i])))
    return chosen


class SelectorTests(TestCase):
    def test_bad_arguments(self):
        for k in (-1, 2):
            with self.assertRaises(ValueError):
                select([set()], k)
        with self.assertRaises(ValueError):
            select([set()], 0, [])
        with self.assertRaises(TypeError):
            select([{1}], 0.5)

    def test_empty(self):
        self.assertEqual(select([], 0), [])
        self.assertEqual(select([{4}], 0), [])
        self.assertEqual(select([set()] * 6, 3), [0, 1, 2])
        self.assertEqual(select([set()] * 2, 2), [0, 1])

    def test_duplicates_and_arbitrary_ints(self):
        rows = [{-17}, {-17}, {10**100}, {10**100}]
        got = select(rows, 3)
        self.assertEqual(len(set(got)), 3)
        self.assertEqual(evaluate(rows)(got)[0], 2)

    def test_priorities(self):
        self.assertEqual(select([{1}, {2}, {2}], 1), [0])
        self.assertEqual(select([{2}, {1}, {2}], 1), [1])
        self.assertEqual(select([{1}, {2}, {2}], 1, [set(), {0}, set()]), [1])
        self.assertEqual(select([{1, 2}, {2}], 1, [set(), set(range(100))]), [0])
        self.assertEqual(select([set(), set()], 1, [set(), {0}]), [1])

    def test_greedy_trap_requires_two_replacements(self):
        overlap = set(range(14, 18))
        rows = [set(range(6)) | overlap, set(range(6, 12)) | overlap,
                {0, 1, 2, 6, 7, 8, 12, 14, 15}, {3, 4, 5, 9, 10, 11, 13, 16, 17}]
        score = evaluate(rows)
        self.assertEqual(greedy(4, 2, score), [0, 1])
        self.assertEqual(score([0, 1])[0], 16)
        self.assertTrue(all(score([a, b])[0] == 14 for a in [0, 1] for b in [2, 3]))
        self.assertEqual(score(select(rows, 2))[0], 18)

    def test_pair_swap_when_single_search_stalls(self):
        rows = [{1, 2, 8, 9, 16, 18, 20}, {7, 8, 9, 13, 15}, {0, 17, 20, 14},
                {17, 18, 19, 1}, {1, 3, 5, 6, 7, 8, 18, 20}, {3, 6, 7, 8, 10, 13, 19, 20},
                {2, 5, 7, 8, 9, 14, 17}, {17, 10, 5, 6}, {0, 3, 4, 7, 10, 15},
                {1, 5, 10, 12, 20}, {17, 13, 6, 15}, {2, 4, 7, 11, 17, 19}]
        score = evaluate(rows)
        stuck = [8, 0, 11, 9]
        self.assertEqual(score(stuck)[0], 18)
        for j in range(4):
            for i in range(len(rows)):
                self.assertLessEqual(score(stuck[:j] + [i] + stuck[j+1:])[0], 18)
        self.assertEqual(score(select(rows, 4))[0], 19)

    def test_random_small_cases(self):
        rng = Random(889)
        optimum_count = 0
        for trial in range(300):
            n = rng.randint(4, 10)
            k = rng.randint(1, min(n, 5))
            rows = [set(rng.sample(range(16), rng.randint(0, 8))) for _ in range(n)]
            paths = [set(rng.sample(range(9), rng.randint(0, 5))) for _ in range(n)] if trial % 2 else None
            expected_rows = [group.copy() for group in rows]
            expected_paths = [group.copy() for group in paths] if paths else None
            score = evaluate(rows, paths)
            picks = select(rows, k, paths)
            self.assertEqual(picks, select(rows, k, paths))
            self.assertEqual(rows, expected_rows)
            self.assertEqual(paths, expected_paths)
            self.assertEqual(len(picks), k)
            self.assertEqual(len(set(picks)), k)
            self.assertTrue(all(0 <= i < n for i in picks))
            result = score(picks)
            self.assertGreaterEqual(result, score(greedy(n, k, score)))
            self.assertGreaterEqual(result, score(greedy(n, k, lambda p: score(p)[0])))
            optimum = max(map(score, combinations(range(n), k)))
            self.assertLessEqual(result, optimum)
            optimum_count += result == optimum
        print(f"Matched exact optimum on {optimum_count}/300 small cases")


if __name__ == "__main__":
    from unittest import main
    main()
