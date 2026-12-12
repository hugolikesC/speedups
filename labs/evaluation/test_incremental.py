"""Run with `python3 -B -m unittest -v test_incremental` in this directory."""

from fractions import Fraction
import random
import unittest

if __package__:
    from .incremental import IncrementalScores
else:
    from incremental import IncrementalScores


def rescore(rows):
    """Independent full scan using each class's TP, FP and FN counts."""
    pairs = tuple(rows)
    if not pairs:
        return Fraction(0), Fraction(0)
    classes = {value for pair in pairs for value in pair}
    accuracy = Fraction(sum(left == right for left, right in pairs), len(pairs))
    total = Fraction(0)
    for label in classes:
        tp = fp = fn = 0
        for left, right in pairs:
            if left == label:
                if right == label:
                    tp += 1
                else:
                    fn += 1
            elif right == label:
                fp += 1
        total += Fraction(2 * tp, 2 * tp + fp + fn)
    return accuracy, total / len(classes)


class AgreementTests(unittest.TestCase):
    def check(self, scores, reference):
        self.assertEqual(len(scores), len(reference))
        actual = scores.scores()
        self.assertEqual(actual, rescore(reference.values()))
        self.assertTrue(all(type(item) is Fraction for item in actual))
        self.assertEqual(scores.scores(), actual)

    def test_union_includes_classes_seen_on_one_side(self):
        pairs = [("red", "red"), ("red", "blue"), ("gold", "red"), ("blue", "blue")]
        table = IncrementalScores(iter(pairs))
        self.assertEqual(table.scores(), (Fraction(1, 2), Fraction(7, 18)))
        table.remove(2)
        table.update(1, "blue", "blue")
        self.assertEqual(table.scores(), (1, 1))

    def test_columns_are_single_pass_and_strictly_aligned(self):
        table = IncrementalScores.from_columns(iter("xxy"), iter("xyy"))
        self.assertEqual(table.scores(), (Fraction(2, 3), Fraction(2, 3)))
        with self.assertRaises(ValueError):
            IncrementalScores.from_columns(iter([1]), iter([1, 2]))
        with self.assertRaises(ValueError):
            IncrementalScores.from_columns(iter([1, 2]), iter([1]))

    def test_column_snapshots_are_independent(self):
        left, right = [0, 1], [1, 2]
        table = IncrementalScores.from_columns(left, right)
        left[1] = right[0] = "external"
        table.update(0, 1, 1)
        self.check(table, {0: (1, 1), 1: (1, 2)})
        self.assertEqual(left, [0, "external"])
        self.assertEqual(right, ["external", 2])
        with self.assertRaises(ValueError):
            IncrementalScores.from_columns(["a"], ["a", "b"])

    def test_empty_and_retired_ids(self):
        table = IncrementalScores()
        self.check(table, {})
        self.assertEqual(table.append("a", "b"), 0)
        self.assertEqual(table.append("b", "b"), 1)
        table.remove(0)
        self.check(table, {1: ("b", "b")})
        with self.assertRaises(KeyError):
            table.update(0, 2, 3)
        with self.assertRaises(KeyError):
            table.remove(0)
        table.remove(1)
        self.check(table, {})
        self.assertEqual(table.append("c", "d"), 2)
        self.check(table, {2: ("c", "d")})

    def test_empty_and_refill_without_an_intermediate_query(self):
        table = IncrementalScores([(1, 1), (2, 1)])
        table.scores()
        table.remove(1)
        table.remove(0)
        table.append("a", "a")
        table.append("a", "b")
        table.update(2, "b", "a")
        self.check(table, {2: ("b", "a"), 3: ("a", "b")})

    def test_python_equality_and_mixed_labels(self):
        rows = [(True, 1), (1, 1.0), (None, None), ((1, "x"), (True, "x"))]
        table = IncrementalScores(rows)
        self.assertEqual(table.scores(), (1, 1))
        table.append(None, "other")
        rows.append((None, "other"))
        self.check(table, dict(enumerate(rows)))

    def test_invalid_edits_leave_entries_and_pending_changes_intact(self):
        table = IncrementalScores([("p", "p"), ("q", "p")])
        table.scores()
        table.update(1, "r", "q")
        for bad, error in [([], TypeError), (([],), TypeError), (float("nan"), ValueError)]:
            with self.assertRaises(error):
                table.update(0, "other", bad)
            with self.assertRaises(error):
                table.append(bad, "other")
            with self.assertRaises(error):
                IncrementalScores([("ok", "ok"), ("other", bad)])
        for bad_id in (True, 0.0, "1", None, []):
            with self.assertRaises(TypeError):
                table.update(bad_id, "new", "new")
            with self.assertRaises(TypeError):
                table.remove(bad_id)
        with self.assertRaises(KeyError):
            table.remove(-1)
        with self.assertRaises(KeyError):
            table.update(10, "new", "new")
        self.check(table, {0: ("p", "p"), 1: ("r", "q")})
        self.assertEqual(table.append("s", "s"), 2)
        table.remove(0)
        self.check(table, {1: ("r", "q"), 2: ("s", "s")})

    def test_exact_fraction_beyond_binary_float_precision(self):
        pairs = []
        for count in (3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53):
            pairs.append((count, count))
            pairs.extend([(count, "other")] * (count - 2))
        table = IncrementalScores(pairs)
        self.check(table, dict(enumerate(pairs)))
        self.assertGreater(table.scores()[1].denominator, 2**53)
        for i in range(12):
            table.update(i, "other", "other")
            pairs[i] = ("other", "other")
        self.check(table, dict(enumerate(pairs)))

    def test_sparse_edit_leaves_unrelated_labels_untouched(self):
        class Probe:
            visits = 0

            def __hash__(self):
                self.visits += 1
                return 701

        probe = Probe()
        table = IncrementalScores([(probe, probe)] * 1000 + [(1, 2)])
        table.scores()
        probe.visits = 0
        table.update(1000, 2, 2)
        self.assertEqual(table.scores(), (1, 1))
        table.append(3, 1)
        table.remove(1000)
        table.scores()
        self.assertEqual(probe.visits, 0)

    def test_batch_is_atomic_on_invalid_and_interrupted_input(self):
        table = IncrementalScores([(0, 1), (1, 1), (2, 2)])
        table.scores()
        table.remove(1)
        self.assertEqual(table.append(3, 3), 3)
        reference = {0: (0, 1), 2: (2, 2), 3: (3, 3)}
        for invalid, error in [
            ((1, 1, 1), KeyError), ((True, 1, 2), TypeError),
            ((0, frozenset({1}), {1}), TypeError),
            ((0, 2, []), TypeError), ((2, float("nan"), 2), ValueError),
            ((0, 2), ValueError),
        ]:
            with self.assertRaises(error):
                table.batch_update([(3, 2, 1), invalid, (0, 4, 4)])

        def interrupted():
            yield 0, 4, 4
            yield 3, 3, 2
            raise RuntimeError("data source stopped")

        with self.assertRaises(RuntimeError):
            table.batch_update(interrupted())
        self.check(table, reference)
        table.batch_update([(3, 0, 0), (0, 2, 2), (3, 4, 3)])
        self.check(table, {0: (2, 2), 2: (2, 2), 3: (4, 3)})

    def test_batch_uses_values_left_by_reentrant_iterator(self):
        table = IncrementalScores([("a", "a")])
        table.scores()

        def changes():
            yield 0, "b", "b"
            table.update(0, "c", "d")

        table.batch_update(changes())
        self.check(table, {0: ("b", "b")})
        table.remove(0)
        self.check(table, {})

    def test_reentrant_removal_aborts_all_staged_edits(self):
        table = IncrementalScores([("a", "a"), ("b", "b")])
        table.scores()

        def changes():
            yield 0, "x", "y"
            yield 1, "c", "c"
            table.remove(1)
            table.append("k", "l")

        with self.assertRaises(KeyError):
            table.batch_update(changes())
        self.check(table, {0: ("a", "a"), 2: ("k", "l")})

    def test_random_batches_match_sequential_updates_and_rescan(self):
        rng = random.Random(298)
        reference = {i: (rng.randrange(8), rng.randrange(8)) for i in range(50)}
        batch = IncrementalScores(reference.values())
        sequential = IncrementalScores(reference.values())
        for table in (batch, sequential):
            table.remove(3)
            table.append("new", 0)
            table.batch_update([])
        del reference[3]
        reference[50] = ("new", 0)
        ids = tuple(reference)
        for _ in range(80):
            edits = [(rng.choice(ids), rng.randrange(12), rng.randrange(12))
                     for _ in range(rng.randrange(100))]
            batch.batch_update(iter(edits))
            for i, a, b in edits:
                sequential.update(i, a, b)
                reference[i] = (a, b)
            self.check(batch, reference)
            self.assertEqual(batch.scores(), sequential.scores())

    def test_random_edit_sequences_against_full_rescan(self):
        labels = [-2**80, 0, True, 1, "west", "east", None, ("a", 2), frozenset({3})]
        for seed in (0, 1, 42, 491):
            rng = random.Random(seed)

            def pair():
                return rng.choice(labels), rng.choice(labels)

            reference = {i: pair() for i in range(32)}
            table = IncrementalScores(iter(reference.values()))
            next_id = len(reference)
            self.check(table, reference)
            for step in range(500):
                action = rng.randrange(4)
                if not reference or action == 0:
                    row = pair()
                    self.assertEqual(table.append(*row), next_id)
                    reference[next_id] = row
                    next_id += 1
                else:
                    index = rng.choice(tuple(reference))
                    if action == 1:
                        table.remove(index)
                        del reference[index]
                    else:
                        row = pair()
                        table.update(index, *row)
                        reference[index] = row
                if step % (1 if seed == 0 else 13) == 0:
                    self.check(table, reference)
            self.check(table, reference)


if __name__ == "__main__":
    unittest.main()
