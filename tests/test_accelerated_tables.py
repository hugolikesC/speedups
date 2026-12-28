"""Finite-domain transformations, including transactional failure paths."""
from random import Random
import unittest

from speedups.accelerator import Accelerator, BatchStats


class DomainTests(unittest.TestCase):
    def test_binary_delete_replace_and_keep(self):
        binary = (Accelerator(verify=True).map(lambda b: None if b == 0 else b)
                  .then(lambda b: 255 - b if b is not None else None).bytes())
        self.assertEqual(binary.size, 256)
        self.assertEqual(binary(b"\0\xff\x01\0"), b"\0\xfe")
        self.assertEqual(binary.stats.inputs, 4)
        self.assertEqual(binary.stats.evaluations, 256)
        self.assertEqual(binary(bytes(range(256))), bytes(reversed(range(255))))
        self.assertEqual(binary.stats.evaluations, 0)
        self.assertEqual(binary.stats.inputs, 256)
        self.assertEqual(binary(b""), b"")
        self.assertIsNone(binary.fields)
        self.assertEqual(Accelerator().map(lambda b: None).bytes()(b"many"), b"")

    def test_table_preserves_value_types_and_small_gathers(self):
        answers = (None, (), (1,), True, 1, (False, -0.0))
        program = Accelerator(verify=True).map(answers.__getitem__).table(len(answers))
        self.assertEqual(program(()), ())
        self.assertEqual(program((1,)), ((),))
        self.assertEqual(program((2,)), ((1,),))
        self.assertEqual(program((4, 3, 5, 0)), (1, True, (False, -0.0), None))
        self.assertIs(program((4, 3))[1], True)
        self.assertIs(type(program((4, 3))[0]), int)
        self.assertEqual(program.stats.evaluations, 0)

    def test_ranking_after_selection_and_ties(self):
        scores = (-100, 8, 2**150, 8, 0)
        op = Accelerator(verify=True).map(scores.__getitem__).top(4).table(5)
        self.assertEqual(op((3, 2, 2, 1, 3, 4)), (1, 2, 0, 3))
        self.assertEqual(op((0, 0, 0, 0)), tuple(range(4)))
        with self.assertRaises(ValueError):
            op((0, 0, 0))
        with self.assertRaises(TypeError):
            Accelerator().map(lambda x: x if x else False).top(1).table(2)((1,))

    def test_state_fork_branch_changes_and_reset(self):
        def choose(i, read):
            return read(read("source")) if i == 42 else i

        source = Accelerator(verify=True).watch(
            choose, {"source": "a", "a": 1, "b": 9, "unused": 3})
        source((42,), {"a": 9})
        op = source.bytes()
        self.assertEqual(op(b"*"), b"\t")
        self.assertEqual(op(b"", {"source": "b"}), b"")
        self.assertEqual(op.stats.evaluations, 1)
        self.assertEqual(op(b"*", {"a": 2}), b"\t")
        self.assertEqual(op.stats.evaluations, 0)
        self.assertEqual(op(b"**", {"b": 3}), b"\x03\x03")
        self.assertEqual(op.stats.evaluations, 1)
        self.assertEqual(op.stats.inputs, 2)
        op.clear()
        self.assertEqual(op.stats, BatchStats())
        self.assertEqual(op(b"*"), b"\x03")
        self.assertEqual(op.stats.evaluations, 256)
        op.reset()
        self.assertEqual(op.fields, source.fields)
        self.assertEqual(op(b"*"), b"\t")
        self.assertEqual(source.fields["b"], 9)

    def test_invalid_unused_byte_never_commits(self):
        op = Accelerator().watch(lambda i, r: r("a") if i == 19 else i, {"a": 43}).bytes()
        self.assertEqual(op(b"\x13"), b"+")
        old = op.stats
        for bad, error in [(256, ValueError), (-1, ValueError), (True, TypeError),
                           (b"1", TypeError), (1.0, TypeError)]:
            with self.assertRaises(error):
                op(b"", {"a": bad})
            self.assertEqual(op.fields, {"a": 43})
            self.assertEqual(op.stats, old)
        self.assertEqual(op(b"\x13"), b"+")
        self.assertEqual(op(b"\x13", {"a": None}), b"")

    def test_validation(self):
        class SubInt(int):
            pass

        source = Accelerator().map(int)
        for size in (True, 1.0, SubInt(1)):
            with self.assertRaises(TypeError):
                source.table(size)
        for size in (-1, 0):
            with self.assertRaises(ValueError):
                source.table(size)
        lookup = source.table(3)
        for bad in ([1], (True,), (SubInt(1),), (2.0,), (None,), b""):
            with self.assertRaises(TypeError):
                lookup(bad)
        for bad in ((-1,), (3,), (2**300,)):
            with self.assertRaises(ValueError):
                lookup(bad)
        for bad in ("", (), bytearray(b"q"), memoryview(b"q")):
            with self.assertRaises(TypeError):
                source.bytes()(bad)
        with self.assertRaises(TypeError):
            lookup((1,), {})
        with self.assertRaises(ValueError):
            source.top(1).bytes()
        emitted = source.emit(("a",))
        with self.assertRaises(ValueError):
            emitted.table(3)
        with self.assertRaises(ValueError):
            emitted.bytes()

    def test_projected_keys_and_independent_verification(self):
        source = Accelerator(strategy="reuse", verify=True)
        safe = source.map(lambda i: i % 3, key=lambda i: i % 3).table(17)
        self.assertEqual(safe((8, 7, 10)), (2, 1, 1))
        self.assertEqual(safe.stats.evaluations, 3)
        bad = source.watch(lambda i, r: i + r("a"), {"a": 0}, key=lambda i: 0).table(17)
        with self.assertRaises(AssertionError):
            bad((0,), {"a": 1})
        self.assertEqual(bad.fields, {"a": 0})
        self.assertEqual(bad.stats, BatchStats())

    def test_no_reentry_or_partial_update(self):
        def function(i, read):
            if read("fail") and i == 3:
                op((1,))
            if read("stop") and i == 2:
                raise StopIteration
            return i

        op = Accelerator().watch(function, {"fail": 0, "stop": 0}).table(4)
        self.assertEqual(op((2,)), (2,))
        for flag in ("fail", "stop"):
            with self.assertRaises(RuntimeError):
                op((1,), {flag: 1})
            self.assertEqual(op.fields, {"fail": 0, "stop": 0})
            self.assertEqual(op((2, 3)), (2, 3))

    def test_randomized_revisions(self):
        def read_value(i, read):
            return (read(str(i % 5)) + i) % 256

        rng = Random(201)
        for strategy in ("direct", "auto", "reuse"):
            for capacity in (0, 3, 64, 256):
                engine = Accelerator(strategy=strategy, verify=True, capacity=capacity)
                state = {str(i): i for i in range(5)}
                program = engine.watch(read_value, state)
                binary = program.bytes()
                lookup = program.table(64)
                leaders = program.top(3).table(64)
                for _ in range(24):
                    change = {str(rng.randrange(5)): rng.randrange(-100, 400)}
                    state.update(change)
                    items = tuple(rng.randrange(64) for _ in range(rng.randrange(3, 130)))
                    values = tuple(read_value(i, state.__getitem__) for i in items)
                    order = sorted(range(len(items)), key=values.__getitem__, reverse=True)
                    self.assertEqual(binary(bytes(items), change), bytes(values))
                    self.assertEqual(lookup(items, change), values)
                    self.assertEqual(leaders(items, change), tuple(order[:3]))
                    self.assertLessEqual(binary.stats.entries, capacity)
                    self.assertEqual(lookup.fields, state)


if __name__ == "__main__":
    unittest.main()
