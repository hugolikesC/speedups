"""Tests for the public one-pass, batch-local reuse contract."""
from itertools import product
import sys
import sysconfig
import unittest

from speedups.batched import map_batches


class BatchedTests(unittest.TestCase):
    def test_first_occurrence_calls_and_boundary_order(self):
        # Scalar LRU predicts boundary order only. IDs resident at entry
        # stay available through the entire batch, even after many new IDs.
        labels = ["", "A", "é", "e\u0301"]
        calls = []

        def evaluate(q):
            calls.append(q)
            return q.encode()

        for k in (1, 2, 3, 4):
            for word in product(labels, repeat=4):
                batches = [labels[:k], list(word), [], labels[::-1], list(word)]
                rows = map_batches(evaluate, iter(batches), k)
                resident = []
                for batch in batches:
                    seen = set(resident)
                    expected_calls = []
                    for q in batch:
                        if q not in seen:
                            expected_calls.append(q)
                            seen.add(q)
                        if q in resident:
                            resident.remove(q)
                        resident.append(q)
                        if len(resident) > k:
                            resident.pop(0)
                    self.assertEqual(next(rows), [q.encode() for q in batch])
                    self.assertEqual(calls, expected_calls, (k, word, batch))
                    calls.clear()
                with self.assertRaises(StopIteration):
                    next(rows)
                self.assertEqual(calls, [])

    def test_one_pass_recycled_inputs_and_caller_owned_outputs(self):
        pulled, buffer = [], []

        def source():
            for ids in (["A", "B", "A"], [], [], ["B", "A"]):
                pulled.append(ids)
                buffer[:] = ids
                yield buffer
            pulled.append(None)

        rows = map_batches(lambda q: q, source(), 2)
        self.assertIs(iter(rows), rows)
        self.assertEqual(pulled, [])
        held = []
        for i in range(4):
            row = next(rows)
            self.assertEqual(len(pulled), i + 1)
            self.assertIs(type(row), list)
            self.assertIsNot(row, buffer)
            self.assertEqual(row, pulled[i])
            self.assertEqual(buffer, pulled[i])
            self.assertTrue(all(row is not old for old, _ in held))
            buffer.clear()
            self.assertEqual(row, pulled[i])
            if i % 2 == 0:
                row[:] = ["changed by caller"]
            held.append((row, row.copy()))
        with self.assertRaises(StopIteration):
            next(rows)
        self.assertEqual([row for row, _ in held], [copy for _, copy in held])
        self.assertEqual(list(map_batches(str, iter(()), 1)), [])

    def test_shareable_answers_are_opaque(self):
        class Opaque:
            __slots__ = ()
            __hash__ = None

            def __eq__(self, other):
                raise AssertionError("compared answer")

            def __bool__(self):
                raise AssertionError("tested answer truthiness")

        values = [None, False, 0, b"", "", (), frozenset({3}), float("nan"), Opaque()]
        keys = [str(i) + "\0" for i in range(len(values))]
        table = dict(zip(keys, values))
        calls = []

        def evaluate(q):
            calls.append(q)
            return table[q]

        batches = [keys * 2, keys[::-1]]
        for row, ids in zip(map_batches(evaluate, batches, 2**80), batches, strict=True):
            self.assertEqual(len(row), len(ids))
            for answer, q in zip(row, ids):
                self.assertIs(answer, table[q])
        self.assertEqual(calls, keys)

    def test_caches_are_per_iterator(self):
        calls = []

        def evaluate(q):
            calls.append(q)
            return q

        a, b = (map_batches(evaluate, [["A"], ["A"]], 1) for _ in range(2))
        for rows in (a, b, a, b):
            self.assertEqual(next(rows), ["A"])
        self.assertEqual(calls, ["A", "A"])

    def test_validation_starts_at_first_next(self):
        class Number(int):
            pass

        class Key(str):
            pass

        class Batch(list):
            pass

        with self.assertRaises(TypeError):
            map_batches(str, [])
        for capacity in (True, False, 1.0, None, "2", Number(1)):
            rows = map_batches(str, [], capacity)
            with self.assertRaises(TypeError):
                next(rows)
        for capacity in (0, -1, -(2**80)):
            rows = map_batches(str, [], capacity)
            with self.assertRaises(ValueError):
                next(rows)
        rows = map_batches(None, [], 1)
        with self.assertRaises(TypeError):
            next(rows)
        for batch in (Batch(), Batch(["x"]), ("x",), "x", None,
                      [Key("x")], [0], [True], [b"x"], [None], [[]]):
            rows = map_batches(str, [batch], 1)
            with self.assertRaises(TypeError):
                next(rows)
        rows = map_batches(str, [["x"], [Key("x")]], 1)
        self.assertEqual(next(rows), ["x"])
        with self.assertRaises(TypeError):
            next(rows)

    def test_source_error_reaches_caller_on_next_pull(self):
        failure = ValueError("source failed")

        def source():
            yield ["ok"]
            raise failure

        rows = map_batches(str, source(), 1)
        self.assertEqual(next(rows), ["ok"])
        with self.assertRaises(ValueError) as caught:
            next(rows)
        self.assertIs(caught.exception, failure)

    def test_callback_errors_are_not_end_of_input(self):
        for failure in (LookupError("missing"), StopIteration("callback")):
            def evaluate(q):
                if q == "bad":
                    raise failure
                return q

            rows = map_batches(evaluate, [["ok"], ["ok", "bad"], []], 1)
            self.assertEqual(next(rows), ["ok"])
            if isinstance(failure, StopIteration):
                with self.assertRaises(RuntimeError) as caught:
                    next(rows)
                self.assertIs(caught.exception.__cause__, failure)
            else:
                with self.assertRaises(LookupError) as caught:
                    next(rows)
                self.assertIs(caught.exception, failure)
            with self.assertRaises(StopIteration):
                next(rows)

    @unittest.skipUnless(sys.implementation.name == "cpython"
                         and not sysconfig.get_config_var("Py_GIL_DISABLED")
                         and sys.gettrace() is None, "requires untraced GIL CPython")
    def test_dropped_output_releases_evicted_answer_before_next_pull(self):
        # Exact bytes and lists cannot be weakly referenced. Compare stable
        # CPython reference counts with the same single caller-owned bank.
        bank = {"old": bytes(bytearray(65537)), "new": b"new"}
        baseline = sys.getrefcount(bank["old"])
        rows = map_batches(bank.__getitem__, [["old", "new"], ["new"]], 1)
        row = next(rows)
        self.assertIs(row[0], bank["old"])
        del row
        self.assertEqual(sys.getrefcount(bank["old"]), baseline)
        self.assertEqual(next(rows), [b"new"])


if __name__ == "__main__":
    unittest.main()
