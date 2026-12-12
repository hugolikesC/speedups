"""Check the oracle against a separate rational implementation."""

import math
import random
import unittest
from fractions import Fraction
from functools import cmp_to_key
from itertools import product
from struct import pack, unpack

from .oracle import (cancellation_cases, check_cases, cosine_key, exact_dot, f32,
                     fixture_cases, parallel_cases, rank, stress_cases)


def reference(query, rows, metric):
    """Decompose Python floats as ratios and compare by cross-multiplication."""
    q = list(map(Fraction.from_float, query))
    entries = []
    for i, row in enumerate(rows):
        r = list(map(Fraction.from_float, row))
        dot = sum(a*b for a, b in zip(q, r, strict=True))
        square = sum(b*b for b in r)
        if not square:
            square = 1  # Its numerator vanishes.
        entries.append((dot, square, i))

    def compare(a, b):
        x, xx, i = a
        y, yy, j = b
        if metric == "dot" or x*y <= 0:
            diff = x - y
        else:
            diff = x*x*yy - y*y*xx
            if x < 0:
                diff = -diff
        if diff:
            return -1 if diff > 0 else 1
        return i - j

    return [i for _, _, i in sorted(entries, key=cmp_to_key(compare))]


class OracleTest(unittest.TestCase):
    def test_curated_and_parameterized_cases(self):
        self.assertEqual(check_cases(rank), 17)
        self.assertEqual(check_cases(rank, stress_cases()), 168)
        for name, q, rows, k, metric, expected in fixture_cases():
            with self.subTest(case=name):
                self.assertEqual(reference(q, rows, metric)[:k], expected)
                for v in [q, *rows]:
                    self.assertTrue(all(x == f32(x) for x in v))

    def test_grid(self):
        t = 2.**-149
        m = float.fromhex("0x1.fffffep127")
        grid = list(product((-m, -1., -t, 0., t, 1., m), repeat=2))
        for q in grid:
            for metric in ("dot", "cosine"):
                with self.subTest(query=q, metric=metric):
                    self.assertEqual(rank(q, grid, len(grid), metric),
                                     reference(q, grid, metric))

    def test_raw_patterns(self):
        rng = random.Random(76397)

        def coordinate():
            while True:
                x, = unpack(">f", pack(">I", rng.getrandbits(32)))
                if math.isfinite(x):
                    return x

        for d in (1, 2, 3, 7, 8, 9, 17, 32, 65):
            q = [coordinate() for _ in range(d)]
            rows = [[coordinate() for _ in range(d)] for _ in range(9)]
            rows += [q, [0.]*d, rows[3], [-x for x in q]]
            for metric in ("dot", "cosine"):
                with self.subTest(d=d, metric=metric):
                    self.assertEqual(rank(q, rows, len(rows), metric),
                                     reference(q, rows, metric))

    def test_scalar_conversion(self):
        t = 2.**-149
        self.assertEqual(f32(1. + 2.**-24), 1.)
        self.assertEqual(f32(1. + 3*2.**-24), 1. + 2.**-22)
        self.assertEqual(f32(t/2), 0.)
        self.assertEqual(f32(1.5*t), 2*t)
        self.assertEqual(math.copysign(1., f32(-0.)), -1.)
        self.assertEqual(exact_dot([1., t], [1., t]), 1 + Fraction(1, 2**298))
        self.assertEqual(cosine_key([1., 0.], [-3., 4.]), Fraction(-9, 25))
        self.assertEqual(cosine_key([0.], [-1.]), 0)

    def test_hard_cases_actually_collide(self):
        q, rows = next(cancellation_cases((3,)))[1:3]
        rounded = 0.
        for x, y in zip(q, rows[3]):
            rounded += x*y
        self.assertEqual(rounded, 0.)
        self.assertEqual(exact_dot(q, rows[3]), 1)
        for _, q, rows, _, _, _ in parallel_cases((9,)):
            keys = [cosine_key(q, row) for row in rows]
            self.assertEqual(len(set(keys)), 8)
            self.assertEqual(len(set(map(float, keys))), 1)
        t = 2.**-149
        m = float.fromhex("0x1.fffffep127")
        key = cosine_key([m, m, t], [m, -m, t])
        self.assertGreater(key, 0)
        self.assertEqual(float(key), 0.)

    def test_errors(self):
        for value in (math.inf, -math.inf, math.nan, 2.**128, 10**1000):
            with self.assertRaises(ValueError):
                rank([value], [], 0)
            with self.assertRaises(ValueError):
                rank([0.], [[0.], [value]], 0)
        for value in (1j, "1", b"0"):
            with self.assertRaises(TypeError):
                rank([value], [], 0)
            with self.assertRaises(TypeError):
                rank(value, [], 0)
        with self.assertRaises(ValueError):
            rank([], [], 0)
        with self.assertRaises(ValueError):
            rank([1.], [[1., 1.]], 0)
        with self.assertRaises(ValueError):
            rank([1.], [[1.]], -1)
        with self.assertRaises(TypeError):
            rank([1.], [[1.]], 1.)
        with self.assertRaises(ValueError):
            rank([1.], [], 0, "euclidean")
        with self.assertRaises(AssertionError):
            check_cases(lambda *args: [])


if __name__ == "__main__":
    unittest.main()
