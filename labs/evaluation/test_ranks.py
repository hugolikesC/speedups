"""Check ranked aggregates against definitions on small examples and edits."""
from fractions import Fraction
from itertools import combinations_with_replacement, product
from random import Random
import unittest

from ranks import RankTable, Report


def brute(rows, bins, reward, penalty):
    positives = [s for s, flag in rows if flag]
    negatives = [s for s, flag in rows if not flag]
    twice = sum((a > b) * 2 + (a == b) for a in positives for b in negatives)
    candidates = []
    for t in range(bins + 1):
        a = sum(s >= t for s in positives)
        b = sum(s >= t for s in negatives)
        candidates.append((a * reward - b * penalty, a + b, t, a, b))
    gain, _, t, a, b = max(candidates)
    return Report(len(positives), len(negatives), twice, t, a, b, gain)


def selected(rows, threshold):
    accepted = [flag for score, flag in rows if score >= threshold]
    return accepted.count(True), accepted.count(False)


class RankTests(unittest.TestCase):
    def test_enumerated(self):
        for bins in (1, 3, 4):
            items = list(product(range(bins), (True, False)))
            for n in range(5):
                for rows in combinations_with_replacement(items, n):
                    for reward, penalty in ((1, 0), (1, 1), (2, 7)):
                        table = RankTable(bins, rows, reward=reward, penalty=penalty)
                        self.assertEqual(table.report(), brute(rows, bins, reward, penalty))
                        for cut in range(bins + 1):
                            self.assertEqual(table.at(cut), selected(rows, cut))
                        order = sorted((s for s, _ in rows), reverse=True)
                        for k, cut in enumerate([bins] + order):
                            self.assertEqual(table.top(k), (cut, *selected(rows, cut)))

    def test_sparse_and_dense(self):
        rng = Random(9084)
        for bins in (1, 2, 17, 64, 101):
            def row():
                return rng.randrange(bins), bool(rng.getrandbits(1))
            rows = [row() for _ in range(63)]
            table = RankTable(bins, iter(rows), reward=5, penalty=3)
            for epoch in range(57):
                if epoch % 3 == 0:
                    i, new = rng.randrange(len(rows)), row()
                    table.replace(rows[i], new)
                    rows[i] = new
                else:
                    batch = []
                    for _ in range(rng.choice((1, 2, 10, 47))):
                        if rows and (len(rows) > 74 or rng.random() < 0.44):
                            batch.append((*rows.pop(rng.randrange(len(rows))), -1))
                        else:
                            rows.append(row())
                            batch.append((*rows[-1], 1))
                    rng.shuffle(batch)
                    table.adjust(iter(batch))
                expected = brute(rows, bins, 5, 3)
                self.assertEqual(table.report(), expected)
                self.assertEqual(table.at(expected.threshold), selected(rows, expected.threshold))
                if rows:
                    k = rng.randint(1, len(rows))
                    cut = sorted((s for s, _ in rows), reverse=True)[k - 1]
                    self.assertEqual(table.top(k), (cut, *selected(rows, cut)))

    def test_exact_large_ties(self):
        k = 10**50 + 3
        t = RankTable(7, penalty=2)
        t.adjust([(5, True, 2*k), (5, False, k), (4, False, k)])
        self.assertEqual(t.report(), Report(2*k, 2*k, 6*k*k, 5, 2*k, k, 0))
        self.assertEqual(t.report().auc, Fraction(3, 4))
        self.assertEqual(t.report().precision, Fraction(2, 3))
        self.assertEqual(t.report().recall, 1)
        self.assertEqual(t.report().coverage, Fraction(3, 4))
        self.assertEqual(t.top(1), (5, 2*k, k))
        self.assertEqual(t.top(4*k), (4, 2*k, 2*k))
        t.adjust([(4, False, -k), (5, True, -2*k), (5, False, -k)])
        self.assertEqual(t.report(), Report(0, 0, 0, 7, 0, 0, 0))
        self.assertIsNone(t.report().auc)
        self.assertIsNone(t.report().coverage)
        self.assertIsNone(t.report().precision)
        self.assertIsNone(t.report().recall)
        t.adjust([(1, False, -4), (1, False, 5)])
        self.assertEqual(t.report().threshold, 7)
        self.assertIsNone(t.report().auc)

    def test_bad_input_does_not_change_data(self):
        table = RankTable(9, [(1, True), (4, False)])
        old = table.report()
        def broken():
            yield (2, True, 2)
            raise RuntimeError("source unavailable")
        with self.assertRaises(RuntimeError):
            table.adjust(broken())
        for bad in ((9, True, 0), (-1, False, 0), (3, True, -1), (1, True, -2)):
            with self.assertRaises(ValueError):
                table.adjust([(7, True, 3), bad])
        for bad in ((0, 1, 3), (True, False, 0), (0.0, False, 0), (0, False, 1.0)):
            with self.assertRaises(TypeError):
                table.adjust([(3, False, 7), bad])
        for source, target in (((2, False), (2, False)), ((4, False), (-1, True))):
            with self.assertRaises(ValueError):
                table.replace(source, target)
        with self.assertRaises(ValueError):
            table.top(3)
        with self.assertRaises(ValueError):
            table.at(10)
        with self.assertRaises(ValueError):
            RankTable(0)
        with self.assertRaises(ValueError):
            RankTable(2, reward=0)
        with self.assertRaises(ValueError):
            RankTable(2, penalty=-1)
        self.assertEqual(table.report(), old)
        for t in range(10):
            self.assertEqual(table.at(t), selected([(1, True), (4, False)], t))


if __name__ == "__main__":
    unittest.main()
