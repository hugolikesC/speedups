"""Offline checks for shuffled, replayed, partial and malformed worker batches."""
from itertools import product, repeat
import unittest

if __package__:
    from .recovery import RecoveryResult, RetryableError, recover
else:
    from recovery import RecoveryResult, RetryableError, recover


class RecoveryTests(unittest.TestCase):
    def test_shuffled_and_replayed(self):
        ids = ["z", 0, "0", "last"]
        calls = []

        def dispatch(pending, attempt):
            calls.append((pending, attempt))
            if attempt == 1:
                yield "0", None
                yield "z", {"a": False, "b": [1, 2]}
                yield "z", {"b": [1, 2], "a": False}
            else:
                yield "0", None
                yield "last", 1
                yield 0, 0

        result = recover(iter(ids), dispatch)
        self.assertEqual(calls, [(tuple(ids), 1), ((0, "last"), 2)])
        self.assertEqual(list(result.values), ids)
        self.assertEqual(result, RecoveryResult(
            {"z": {"a": False, "b": [1, 2]}, 0: 0, "0": None, "last": 1},
            (), 2, 6, 2))

    def test_interrupted_replies(self):
        def dispatch(pending, attempt):
            if attempt == 1:
                raise RetryableError()
            self.assertEqual(pending, (1, 2) if attempt == 2 else (1,))
            yield 2, False
            raise RetryableError()

        self.assertEqual(recover([1, 2], dispatch), RecoveryResult({2: False}, (1,), 3, 5, 1))

        def fail(pending, attempt):
            raise LookupError()

        with self.assertRaises(LookupError):
            recover([1], fail)

    def test_full_partial_and_stalled_rounds(self):
        def dispatch(ids, attempt):
            if attempt == 1:
                raise RetryableError()
            if attempt == 2:
                return []
            return stream()

        def stream():
            yield 1, None
            yield 2, []
            raise RetryableError()

        self.assertEqual(recover([1, 2], dispatch), RecoveryResult({1: None, 2: []}, (), 3, 6))
        self.assertEqual(recover([1, 2], dispatch, max_attempts=2),
                         RecoveryResult({}, (1, 2), 2, 4))
        self.assertEqual(recover([1], lambda *_: {1: 2}.items()).values, {1: 2})

    def test_non_batches_and_late_errors(self):
        for replies in (None, False, "", b"", {}, {(1, 9): 12}):
            with self.assertRaises(ValueError):
                recover([1], lambda *_: replies)

        def failed(*_):
            yield 1, 2
            raise TypeError("worker failed")

        with self.assertRaisesRegex(TypeError, "worker failed"):
            recover([1], failed)

    def test_foreign_and_conflicting(self):
        # Conflicts must still be detected after the last wanted ID arrives.
        for first, second in [(0, False), (1, 1.0), (0.0, -0.0),
                              ({"x": [True]}, {"x": [1]}), ([1, 2], [2, 1]),
                              ([], {}), (None, "null")]:
            with self.subTest(first=first, second=second), self.assertRaises(ValueError):
                recover([1], lambda *_: [(1, first), (1, second)])
        for pair in [(2, "bad"), ("1", 1), (True, 1), (1.0, 1), (1,), "12", {}, None]:
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                recover([1], lambda *_: [(1, 1), pair])
        with self.assertRaises(ValueError):
            recover([1, 2], lambda ids, attempt: [(1, attempt)])

    def test_deep_replay_and_conflict_at_copyable_depth(self):
        for kind in ("list", "object"):
            def nested(value, depth):
                for _ in range(depth):
                    value = [value] if kind == "list" else {"k": value}
                return value

            # Older Python versions use an extra frame per comprehension.
            # Only require replay for a depth that a single reply accepts.
            depth = 550
            while depth:
                first = nested(0.0, depth)
                try:
                    recover([1], lambda *_: [(1, first)])
                except ValueError as exc:
                    if not isinstance(exc.__cause__, RecursionError):
                        raise
                    depth //= 2
                else:
                    break
            self.assertGreater(depth, 0)
            with self.subTest(kind=kind, case="matching"):
                reply = nested(0.0, depth)
                result = recover([1], lambda *_: [(1, first), (1, reply)])
                self.assertEqual(result.duplicates, 1)
            with self.subTest(kind=kind, case="conflict"):
                conflict = nested(-0.0, depth)
                with self.assertRaisesRegex(ValueError, "conflicting responses"):
                    recover([1], lambda *_: [(1, first), (1, conflict)])

    def test_strict_json_and_snapshots(self):
        cyclic = []
        cyclic.append(cyclic)
        for payload in [float("inf"), {"x": [float("nan")]}, -float("inf"), {1: "x"},
                        (1, 2), b"bytes", cyclic]:
            with self.assertRaises(ValueError):
                recover([1], lambda *_: [(1, payload)])

        def reuse(*_):
            buffer = {"x": []}
            yield 1, buffer
            buffer["x"].append(3)
            yield 2, buffer
            buffer.clear()

        self.assertEqual(recover([1, 2], reuse).values, {1: {"x": []}, 2: {"x": [3]}})

    def test_validation_precedes_dispatch(self):
        def unused(*_):
            self.fail("unexpected dispatch")

        self.assertEqual(recover([], unused), RecoveryResult({}, (), 0, 0))
        for ids in [["x", "x"], [1, 1], [1.0], [""], [None], [True], [[]], "ID", bytearray(b"a")]:
            with self.assertRaises(ValueError):
                recover(ids, unused)
        for limit in [0, -1, True, 1.0]:
            with self.assertRaises(ValueError):
                recover([1], unused, max_attempts=limit)
            with self.assertRaises(ValueError):
                recover([1], unused, max_records_per_attempt=limit)
        with self.assertRaises(ValueError):
            recover([1], lambda *_: repeat((1, 1)), max_records_per_attempt=4)

    def test_all_four_id_drop_patterns(self):
        # All 4,096 three-round delivery masks, including delayed stale replies.
        for masks in product(range(16), repeat=3):
            calls = []

            def dispatch(pending, attempt):
                calls.append(pending)
                return [(i, i) for i in reversed(range(4)) if masks[attempt-1] & (1 << i)]

            result = recover(range(4), dispatch)
            expected = []
            missing = set(range(4))
            received = 0
            for mask in masks:
                if missing:
                    expected.append(tuple(sorted(missing)))
                    received += mask.bit_count()
                    missing.difference_update(i for i in range(4) if mask & (1 << i))
            found = {i: i for i in range(4) if i not in missing}
            self.assertEqual(calls, expected)
            self.assertEqual(list(result.values), list(found))
            self.assertEqual(result, RecoveryResult(found, tuple(sorted(missing)), len(expected),
                                                     sum(map(len, expected)), received-len(found)))


def run():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(RecoveryTests)
    outcome = unittest.TextTestRunner().run(suite)
    if not outcome.wasSuccessful():
        raise AssertionError("recovery tests failed")


if __name__ == "__main__":
    run()
