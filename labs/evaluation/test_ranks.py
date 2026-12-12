"""Check ranked aggregates against definitions on small examples and edits."""
from fractions import Fraction
from itertools import combinations_with_replacement, product
from random import Random
import unittest

from ranks import Frontier, RankTable, Report, Selection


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
    def test_frontier_against_every_cut(self):
        rng = Random(74291)
        for bins in (1, 2, 3, 8, 17):
            for _ in range(55):
                rows = [(rng.randrange(bins), bool(rng.getrandbits(1)))
                        for _ in range(rng.randrange(43))]
                table = RankTable(bins, rows)
                hull = table.frontier()
                self.assertEqual(hull.vertices, Frontier.from_rows(bins, iter(rows)).vertices)
                table.adjust([(0, True, 15)])  # The snapshot must stay fixed.
                cuts = [Selection(s, *selected(rows, s)) for s in range(bins + 1)]
                total = cuts[0].positive
                policies = [(1, 0), (1, 1), (3, 2), (2, 5), (1, 1000), (10**30, 9)]
                self.assertEqual(hull.best_many(iter(policies)), [hull.best(*k) for k in policies])
                for r, p in policies:
                    choice = max(cuts, key=lambda t: (
                        r*t.positive - p*t.negative, t.positive + t.negative, t.threshold))
                    self.assertEqual(hull.best(r, p), choice)
                for u, v in ((1, 4), (1, 1), (4, 1), (5, 7), (1, 10**30)):
                    def score(t):
                        return (Fraction((u+v)*t.positive, u*total + v*(t.positive + t.negative))
                                if total else Fraction(0))
                    winner = max(cuts, key=lambda t: (
                        score(t), t.positive + t.negative, t.threshold))
                    self.assertEqual(hull.best_f(Fraction(u, v)), (winner, score(winner)))
                self.assertIn(hull.best(), hull.vertices)

    def test_arbitrary_denominator_inside_one_lookup_cell(self):
        # The second edge starts at (N,P)=(0,1) and gains (1,3).
        # Its cost cutoff is 1/3. The F cutoff is beta² = 1/12.
        h = Frontier.from_rows(4, [(3, True)] + [(1, True)] * 3 + [(1, False)])
        unit = 10**200
        before, after = Selection(3, 1, 0), Selection(1, 4, 1)
        self.assertEqual(h.best(unit, 3*unit + 1), before)
        self.assertEqual(h.best(1, 3), after)
        self.assertEqual(h.best(unit, 3*unit - 1), after)
        self.assertEqual(h.best_many([(unit, 3*unit+1), (1, 3), (1, 0)]), [before, after, after])
        with self.assertRaises(TypeError):
            h.best_many([(3, 1), (True, 1)])
        with self.assertRaises(ValueError):
            h.best_many([(1, -1)])
        self.assertEqual(h.best_f(Fraction(unit, 12*unit + 1))[0], before)
        self.assertEqual(h.best_f(Fraction(1, 12))[0], after)
        self.assertEqual(h.best_f(Fraction(unit, 12*unit - 1))[0], after)
        # The first hull had an integral scaled key. Here the second
        # denominator is 3 but the largest rise is 4, so S=16.
        h = Frontier.from_rows(4, [(3, True)] * 4 + [(1, True)] * 3 + [(1, False)])
        self.assertEqual(h.best(unit, 3*unit + 1), Selection(3, 4, 0))
        self.assertEqual(h.best(1, 3), Selection(1, 7, 1))
        self.assertEqual(h.best_f(Fraction(4*unit, 21*unit + 1))[0], Selection(3, 4, 0))
        self.assertEqual(h.best_f(Fraction(4, 21))[0], Selection(1, 7, 1))

    def test_frontier_extremes(self):
        table = RankTable(9)
        self.assertEqual(table.frontier().best_f(), (Selection(9, 0, 0), 0))
        table.adjust([(7, False, 12), (4, False, 13)])
        self.assertEqual(table.frontier().best_f(), (Selection(4, 0, 25), 0))
        self.assertEqual(table.frontier().best(), Selection(9, 0, 0))
        table.adjust([(8, True, 10**70), (7, True, 12), (4, True, 13)])
        hull = table.frontier()
        self.assertEqual(len(hull.vertices), 3)
        self.assertEqual(hull.best(), Selection(4, 10**70 + 25, 25))
        self.assertEqual(hull.best(1, 2), Selection(8, 10**70, 0))
        for bad in (True, 1.0, "2"):
            with self.assertRaises(TypeError):
                hull.best_f(bad)
        with self.assertRaises(ValueError):
            hull.best_f(0)
        with self.assertRaises(ValueError):
            hull.best(0, 1)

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

    def test_read_counts_after_iterator(self):
        t = RankTable(4)
        def changes():
            yield (1, True, 1)
            t.adjust([(1, True, 100)])
            yield (1, True, 1)
        t.adjust(changes())
        self.assertEqual(t.at(1), (102, 0))

    def test_interrupted_batch_preserves_separate_edits(self):
        table = RankTable(3)

        def changes():
            yield 0, True, 1
            table.adjust([(1, False, 2)])
            raise RuntimeError("interrupted stream")

        with self.assertRaises(RuntimeError):
            table.adjust(changes())
        self.assertEqual(table.at(0), (0, 2))
        self.assertEqual(table.at(1), (0, 2))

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
