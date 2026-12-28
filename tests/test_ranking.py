"""Differential tests for checked, stateful integer rankings."""

from itertools import product
from random import Random
import unittest
from unittest.mock import patch

from speedups.ranking import TopK


def oracle(scores, k):
    return tuple(sorted(range(len(scores)), key=lambda i: (-scores[i], i))[:k])


def unexpected(*args):
    raise AssertionError("invalid input invoked user code")


class BadTuple(tuple):
    __len__ = __iter__ = __getitem__ = __bool__ = unexpected


class BadInt(int):
    __eq__ = __lt__ = __hash__ = __index__ = unexpected


class RankingTests(unittest.TestCase):
    def replay(self, initial, k, batches):
        ranking = TopK(initial, k)
        scores = list(initial)
        held = []
        for batch in batches:
            for i, score in batch:
                scores[i] = score
            expected = oracle(scores, k)
            reply = ranking.apply(batch)
            self.assertIs(type(reply), tuple)
            self.assertTrue(all(type(i) is int for i in reply))
            self.assertEqual(reply, expected)
            self.assertEqual(ranking.apply(()), expected)
            self.assertEqual(ranking.apply(batch), expected)
            held.append((reply, expected))
        del ranking
        for reply, expected in held:
            self.assertEqual(reply, expected)

    def test_example_and_independence(self):
        initial = (4, 9, 9, 2)
        first = TopK(initial, 2)
        second = TopK(initial, 2)
        held = first.apply(())
        self.assertEqual(held, (1, 2))
        self.assertEqual(first.apply(((0, 9), (1, -2))), (0, 2))
        self.assertEqual(second.apply(((3, 9),)), (1, 2))
        self.assertEqual(first.apply(()), (0, 2))
        self.assertEqual(held, (1, 2))

    def test_constructor_types_and_width(self):
        for initial in ([], [1], range(3), BadTuple((2,)), (True,), (BadInt(3),),
                        (1, 3.0), ("5",), (None,)):
            with self.assertRaises(TypeError):
                TopK(initial, 1)
        for k in (False, 1.0, BadInt(1), None):
            with self.assertRaises(TypeError):
                TopK((1,), k)
        for initial, k in (((), 1), ((1,), 0), ((1,), -1), ((1,), 2)):
            with self.assertRaises(ValueError):
                TopK(initial, k)

    def test_atomic_rejection(self):
        scores = tuple(range(100))
        rank = TopK(scores, 5)
        good = ((0, 110), (92, 111))
        # Invalid at the end of a first call must not initialize altered state.
        with self.assertRaises(ValueError):
            rank.apply(good + ((0, 110),))
        old = rank.apply(())
        self.assertEqual(old, (99, 98, 97, 96, 95))
        for wrong in (None, False, [], {}, BadTuple(()), (BadTuple((8, 5)),),
                      ((BadInt(1), 2),), ((0, BadInt(1)),), ((True, 1),),
                      ((0, False),), ((1.0, 2),), ((1, b"2"),), ([1, 0],)):
            with self.assertRaises(TypeError):
                rank.apply(wrong)
            self.assertEqual(rank.apply(()), old)
        for bad, error in (((-1, 7), ValueError), ((100, 7), ValueError),
                           ((2**1000, 7), ValueError), ((7,), ValueError),
                           ((), ValueError), ((0, 2, 3), ValueError),
                           ((2, None), TypeError), ((False, 3), TypeError)):
            for pos in range(3):
                with self.assertRaises(error):
                    rank.apply(good[:pos] + (bad,) + good[pos:])
                self.assertEqual(rank.apply(()), old)
        with self.assertRaises(ValueError):
            rank.apply(tuple((i, 200) for i in range(90)) + ((7, 200),))
        self.assertEqual(rank.apply(good), (92, 0, 99, 98, 97))
        with self.assertRaises(ValueError):
            rank.apply(((1, 200), (1, 199)))
        self.assertEqual(rank.apply(((92, 0), (0, 0))), old)

    def test_interrupted_edit_discards_the_index(self):
        rank = TopK(tuple(range(128)), 4)
        rank.apply(())
        before = rank.apply(((0, 150),))
        # Interrupt after the previous winner has already been removed.
        with patch("speedups.ranking.bisect_left", side_effect=[0, RuntimeError("stop")]):
            with self.assertRaises(RuntimeError):
                rank.apply(((0, -1), (1, 500)))
        self.assertEqual(rank.apply(()), before)
        self.assertEqual(rank.apply(((0, 0),)), (127, 126, 125, 124))

    def test_all_small_transitions(self):
        for n in (1, 2, 3):
            updates = [tuple((i, v) for i, v in enumerate(values) if v is not None)
                       for values in product((None, -1, 0, 1), repeat=n)]
            for initial in product((-1, 0, 1), repeat=n):
                restore = tuple(enumerate(initial))
                batches = [b for change in updates for b in (change[::-1], restore)]
                for k in range(1, n + 1):
                    self.replay(initial, k, batches)

    def test_unbounded_signed_scores(self):
        huge = 1 << 20000
        initial = tuple((huge, huge - 1, -huge, 0)[i % 4] for i in range(113))
        batches = [((112, huge + 2),), ((0, -huge - 3), (2, huge + 2)),
                   tuple((i, -huge) for i in range(112, -1, -1)),
                   ((99, -huge + 1), (100, -huge + 1)), ((99, -2 * huge),)]
        for k in (1, 7, 56, 112, 113):
            self.replay(initial, k, batches)

    def test_ties_growth_trim_depletion_and_refill(self):
        batches = [(), ((31, -1), (215, -2)), ((215, 0), (7, -1)),
                   tuple((i, 1) for i in range(32, 66)), ((66, 1),)]
        batches.extend(tuple((i, -2) for i in range(a, b))
                       for a, b in ((32, 33), (33, 41), (41, 50), (50, 58)))
        batches.extend([((31, 0), (0, -1)), ((7, 0), (215, 2)),
                        tuple((i, -3) for i in range(65))])
        self.replay((0,) * 257, 7, batches)

    def test_stride_bias_and_repeated_removal(self):
        for high in (-500, 500):
            initial = tuple(high if i % 4 == 0 else i % 17 for i in range(1024))
            for k in (1, 9):
                leaders = oracle(initial, 89)
                self.replay(initial, k, [(), *(((i, -600),) for i in leaders)])

    def test_random_mixed_replacements(self):
        for seed in (307, 891):
            rng = Random(seed)
            for n, k in ((33, 1), (65, 3), (71, 70), (129, 129),
                         (257, 32), (513, 256), (1025, 9), (2048, 91)):
                initial = tuple(rng.randrange(-4, 5) for _ in range(n))
                current = list(initial)
                batches = []
                for size in (1, 2, 8, 9, 0, n // 4 - 1, n // 4, n // 4 + 1,
                             5, n, 2, 3, n // 2, 1, 10, 3) * 4:
                    batch = []
                    for j, i in enumerate(rng.sample(range(n), size)):
                        value = (current[i] if j % 9 == 8 else rng.randrange(-4, 5)
                                 if j % 3 else rng.randrange(-10**25, 10**25))
                        current[i] = value
                        batch.append((i, value))
                    batches.append(tuple(batch))
                self.replay(initial, k, batches)


if __name__ == "__main__":
    unittest.main()
