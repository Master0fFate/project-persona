"""Deterministic maximum coverage with optional secondary features."""

from collections import Counter
from functools import lru_cache
from itertools import combinations
from math import lcm
from operator import index
from random import Random


def select(rows, budget, paths=None) -> list[int]:
    """Return budget distinct zero-based indices for parallel lists of sets.

    Prefer more distinct primary features, then more distinct paths, then a
    larger sum of inverse row frequencies over the covered primary features.
    This is a heuristic. Both primary-only and tie-aware greedy are baselines.
    """
    n, k = len(rows), index(budget)
    if not 0 <= k <= n or (paths is not None and len(paths) != n):
        raise ValueError("Require 0 <= budget <= len(rows) and one path set per row")
    if k == 0 or k == n:
        return list(range(k))

    def encode(groups):
        counts = Counter(x for group in groups for x in group)
        bits = {x: 1 << j for j, x in enumerate(counts)}
        return [sum(bits[x] for x in group) for group in groups], list(counts.values())

    primary, freq = encode(rows)
    secondary, path_freq = encode(paths) if paths is not None else ([0] * n, [])
    full = (len(freq), len(path_freq))
    # Keep the first representative. Duplicate rows still count for rarity.
    unique = {}
    for i, pair in enumerate(zip(primary, secondary)):
        unique.setdefault(pair, i)
    pool = list(unique.values())
    if k >= len(pool):
        used = set(pool)
        return (pool + [i for i in range(n) if i not in used])[:k]

    scale = lcm(*freq)
    weights = [scale // count for count in freq]

    @lru_cache(maxsize=16384)
    def rarity(mask):
        total = 0
        while mask:
            low = mask & -mask
            total += weights[low.bit_length() - 1]
            mask ^= low
        return total

    def cover(chosen):
        a = b = 0
        for i in chosen:
            a |= primary[i]
            b |= secondary[i]
        return a, b

    def score(chosen):
        a, b = cover(chosen)
        return a.bit_count(), b.bit_count(), rarity(a)

    def pick(chosen, candidates, old=None, plain=False):
        a, b = cover(chosen)
        used = set(chosen)
        best = old
        hits = (a | primary[old]).bit_count() if old is not None else -1
        extra = (b | secondary[old]).bit_count() if old is not None else -1
        for i in candidates:
            if i in used:
                continue
            h = (a | primary[i]).bit_count()
            if h < hits or (h == hits and plain):
                continue
            e = (b | secondary[i]).bit_count()
            if h == hits and (e < extra or
                              (e == extra and rarity(primary[i] & ~a) <= rarity(primary[best] & ~a))):
                continue
            best, hits, extra = i, h, e
        return best

    rng = Random(0)
    winner = None
    for start in range(8):
        chosen = []
        while len(chosen) < k:
            # Diversify the first few choices, then always use the full pool.
            options = pool
            if start >= 2 and len(chosen) < (start - 1) * k // 7 + 1:
                options = rng.sample(pool, max(k, len(pool) // (start + 1)))
            chosen.append(pick(chosen, options, plain=start == 0))
        for _ in range(4):
            if score(chosen)[:2] == full:
                return chosen
            changed = False
            for j, old in enumerate(chosen):
                replacement = pick(chosen[:j] + chosen[j + 1:], pool, old)
                if replacement != old:
                    chosen[j] = replacement
                    changed = True
            if not changed:
                break
        if winner is None or score(chosen) > score(winner):
            winner = chosen

    # A single replacement cannot move past two rows that protect each other's
    # gaps. For small suites try replacing them together. Sort by the number of
    # uncovered features a row can add. Stop as soon as the sum cannot improve.
    if 2 <= k <= 16 and score(winner)[0] < full[0]:
        for _ in range(2):
            changed = False
            for left, right in combinations(range(k), 2):
                fixed = [i for j, i in enumerate(winner) if j not in (left, right)]
                base, _ = cover(fixed)
                needed = score(winner)[0] - base.bit_count()
                gains = {}
                for i in pool:
                    extra = primary[i] & ~base
                    if extra:
                        gains.setdefault(extra, i)
                best = sorted(((m.bit_count(), m) for m in gains), reverse=True)[:128]
                for pos, (ca, a) in enumerate(best):
                    if 2 * ca <= needed:
                        break
                    for cb, b in best[pos+1:]:
                        if ca + cb <= needed:
                            break
                        value = (a | b).bit_count()
                        if value > needed:
                            winner[left], winner[right] = gains[a], gains[b]
                            changed = True
                            needed = value
            if not changed:
                break
    return winner
