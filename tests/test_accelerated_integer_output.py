"""Composition of generic programs, exact integer execution and atomic JSON output."""
import json
from operator import neg
import os
from pathlib import Path
from random import Random
import sys
import sysconfig
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from speedups.accelerator import Accelerator


def encode(names, values, style):
    pairs = zip(names, values, strict=True)
    if style == "rows":
        return (json.dumps(sorted(pairs), separators=(",", ":")) + "\n").encode("ascii")
    return json.dumps(dict(pairs), ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def cost(item, read):
    return read("fee" if item % 2 else "net")


class Contract:
    def test_program_shape_and_exact_types(self):
        engine = self.make()
        one = engine.map(abs)
        valid = one.then(neg)
        for invalid in (one, one.top(1), valid.then(int), valid.emit(("x",)),
                        engine.map(abs, key=abs).then(neg), one.then(neg, key=abs)):
            with self.assertRaises(ValueError):
                invalid.as_integers()
        for values, error in (({"": 2}, ValueError), ({"x": True}, TypeError)):
            with self.assertRaises(error):
                engine.watch(cost, values).then(int).as_integers()
        plain = valid.as_integers()
        self.assertIsNone(plain.fields)
        self.assertEqual(plain((-1, 10**80)), (-1, -(10**80)))
        with self.assertRaises(TypeError):
            plain((True,))
        with self.assertRaises(TypeError):
            engine.map(lambda x: False).then(int).as_integers()((1,))
        watched = engine.watch(lambda i, read: i, {}).then(abs).as_integers()
        self.assertEqual(watched.fields, {})
        with self.assertRaises(KeyError):
            watched((1,), {"added": 9})
        for names, error in ((["a"], TypeError), (("a", 2), TypeError), (("a", "a"), ValueError)):
            with self.assertRaises(error):
                plain.emit(names)
        with self.assertRaises(ValueError):
            plain.emit(("x",), style="text")
        with self.assertRaises(ValueError):
            plain.emit(("x",)).emit(("y",))
        with self.assertRaises(ValueError):
            valid.top(2).as_integers().emit(("x",))

    def test_forks_use_current_fields_and_independent_writers(self):
        engine = self.make(strategy="reuse")
        base = engine.watch(cost, {"net": 7, "fee": 4}).then(neg)
        self.assertEqual(base((0,), {"net": 11, "extra": 1}), (-11,))
        numbers = base.as_integers()
        self.assertEqual(numbers.fields, {"net": 11, "fee": 4, "extra": 1})
        self.assertEqual(numbers((0, 1), {"fee": 14}), (-11, -14))
        numbers.fields.clear()
        rows = numbers.emit(("z", "a"))
        sibling = numbers.emit(("z", "a"))
        self.assertIsNot(rows._output.writer, sibling._output.writer)
        numbers((1,), {"fee": 17})
        base((0,), {"net": 12})
        first = rows((0, 1))
        self.assertEqual(first, b'[["a",-14],["z",-11]]\n')
        self.assertEqual(rows((0, 1)), first)
        self.assertEqual(rows.stats, (2, 0, 0, "replay"))
        changed = rows((0, 1), {"net": 5})
        self.assertEqual(changed, b'[["a",-14],["z",-5]]\n')
        rows.fields["fee"] = 900
        rows.clear()
        self.assertEqual(rows.stats, (0, 0, 0, "empty"))
        self.assertEqual(rows((0, 1)), changed)
        self.assertEqual(sibling((0, 1)), first)
        self.assertEqual(numbers((0, 1)), (-11, -17))
        self.assertEqual(base((0, 1)), (-12, -4))
        rows.reset()
        numbers.reset()
        self.assertEqual(rows((0, 1)), first)
        self.assertEqual(numbers((0, 1)), (-11, -4))

    def test_encode_failure_reverts_every_edit_and_count(self):
        for verify in (False, True):
            for strategy in ("direct", "auto", "reuse"):
                for style in ("rows", "object"):
                    names = ("雪", "a\n")
                    op = self.make(strategy=strategy, verify=verify).integers(
                        cost, int, {"net": 1, "fee": 2, "extra": 3}).emit(names, style=style)
                    committed = {"net": 81, "fee": -43, "extra": 17}
                    old = op((0, 1), committed)
                    self.assertEqual(old, encode(names, (81, -43), style))
                    low, high = ((-10**18, 10**18) if style == "rows" else (-(1 << 63), (1 << 63)-1))
                    for ids, bad in (((0, 1), low-1), ((1, 0), high+1), ((0,), 19)):
                        prior = op.stats
                        with self.assertRaises(ValueError):
                            op(ids, {"net": bad, "fee": 99, "extra": -1})
                        self.assertEqual(op.fields, committed)
                        self.assertEqual(op.stats, prior)
                        self.assertEqual(op((1, 0)), encode(names, (-43, 81), style))
                        self.assertEqual(op((0, 1)), old)
                    self.assertEqual(op((0, 1), {"fee": high, "net": low}), encode(names, (low, high), style))
                    self.assertEqual(old, encode(names, (81, -43), style))
                    op.reset()
                    self.assertEqual(op.fields, {"net": 1, "fee": 2, "extra": 3})

    def test_empty_updates_are_atomic(self):
        for style in ("rows", "object"):
            op = self.make().watch(lambda x, r: x + r("n"), {"n": 1}).then(int).as_integers()
            out = op.emit((), style=style)
            self.assertEqual(out((), {"n": 7}), encode((), (), style))
            self.assertEqual(out.fields, {"n": 7})
            prior = out.stats
            with self.assertRaises(ValueError):
                out((3,), {"n": 15})
            self.assertEqual(out.stats, prior)
            self.assertEqual(out.fields, {"n": 7})
            out.clear()
            self.assertEqual(out.stats, (0, 0, 0, "empty"))
            self.assertEqual(out.fields, {"n": 7})
            self.assertEqual(out(()), encode((), (), style))
            self.assertEqual(op.fields, {"n": 1})
            out.reset()
            self.assertEqual(out.fields, {"n": 1})

    def test_failure_and_reentry(self):
        for verify in (False, True):
            def score(item, read):
                if item == 1:
                    source.as_integers()
                if item == 2:
                    op.clear()
                if item == 3:
                    op.reset()
                if item == 4:
                    op((0,))
                if item == 5:
                    op.emit(("x",))
                if item == 6:
                    return op.fields["n"]
                if item == 7:
                    raise StopIteration
                if item == 8:
                    return True
                return item + read("n")

            def post(value):
                if value == 109:
                    raise ArithmeticError
                return value

            source = self.make(verify=verify).watch(score, {"n": 2}).then(post)
            with self.assertRaises(RuntimeError):
                source((1,))
            op = source.as_integers().emit(("x",), style="object")
            old = op((0,), {"n": 12})
            for bad in range(2, 10):
                before = op.stats
                error = {8: TypeError, 9: ArithmeticError}.get(bad, RuntimeError)
                with self.assertRaises(error):
                    op((bad,), {"n": 100})
                self.assertEqual(op.stats, before)
                self.assertEqual(op.fields, {"n": 12})
                self.assertEqual(op((0,)), old)

    def test_verification_failure_after_numeric_or_writer_success(self):
        # Intentional faults after a prior, successful non-initial change.
        multipliers = iter((1, 1, 2, 3, 4, 4))
        op = self.make(verify=True).integers(lambda i, r: next(multipliers)*r("n"),
                                             abs, {"n": 3}).emit(("x",))
        self.assertEqual(op((0,), {"n": 5}), b'[["x",5]]\n')
        before = op.stats
        with self.assertRaises(AssertionError):
            op((1,), {"n": -11})
        self.assertEqual(op.fields, {"n": 5})
        self.assertEqual(op.stats, before)
        self.assertEqual(op((1,)), b'[["x",20]]\n')

        op = self.make(verify=True).integers(cost, int, {"net": 2}).emit(("x",))
        old = op((0,), {"net": 4})
        before = op.stats
        original = op._output.writer

        class Corrupt:
            def encode(self, payload):
                return original.encode(payload) + b"!"

            def clear(self):
                original.clear()

        with patch.object(op._output, "writer", Corrupt()):
            with self.assertRaises(AssertionError):
                op((0,), {"net": 9})
        self.assertEqual(op.stats, before)
        self.assertEqual(op.fields, {"net": 4})
        self.assertEqual(op((0,)), old)

    def test_wide_scores_and_tied_positions(self):
        rng = Random(703787)
        names = ("leader🍋", "2", "二", "")
        for style in ("object", "rows"):
            fields = {"net": 2, "fee": 3}
            op = self.make(verify=True, capacity=13).watch(cost, fields).then(neg).top(4)
            out = op.as_integers().emit(names, style=style)
            for _ in range(64):
                items = tuple(rng.randrange(8) for _ in range(rng.randrange(4, 52)))
                changes = {rng.choice(("net", "fee")): rng.randrange(-2, 3) * (1 << 400)}
                fields.update(changes)
                scores = [fields["fee" if i % 2 else "net"] for i in items]
                order = sorted(range(len(items)), key=lambda i: (scores[i], i))
                self.assertEqual(out(items, changes), encode(names, order[:4], style))
                self.assertEqual(out.fields, fields)


class Portable(Contract, unittest.TestCase):
    make = Accelerator


@unittest.skipUnless(sys.implementation.name == "cpython" and sys.platform in ("darwin", "linux")
                     and sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1")
                     and all(os.environ.get("SPEEDUPS_BUILD_FAST" + key) == "1"
                             for key in ("PROGRAM", "ROWS", "OBJECTS")), "optional native engines")
class Native(Contract, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from speedups import fastprogram, fastrows, fastobjects
        folder = TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        root = Path(folder.name)
        cls.program_path = fastprogram.build(root / "program")
        cls.row_path = fastrows.build(root / "rows")
        cls.object_path = fastobjects.build(root / "object")

    def make(self, **config):
        return Accelerator.from_native(program_path=self.program_path, row_path=self.row_path,
                                       object_path=self.object_path, **config)

    def test_low_level_snapshot_ownership_and_reentry(self):
        from speedups.fastprogram import load

        def score(i, read):
            with self.assertRaises(RuntimeError):
                _ = program.fields
            return read("field-2")

        factory = load(self.program_path)
        self.assertIsNone(factory(int, int, None, None, 2).fields)
        self.assertEqual(factory(score, int, {}, None, 2).fields, {})
        state = {f"field-{i}": (1 << 405) - i for i in range(70)}
        state["\ud800\0"] = -1
        program = factory(score, int, state, None, 4)
        before = program.fields
        self.assertEqual(before, state)
        changes = {k: -v for k, v in state.items()}
        self.assertEqual(program.apply((2,), changes), (changes["field-2"],))
        self.assertEqual(program.fields, changes)
        self.assertEqual(before, state)
        program.fields.clear()
        with self.assertRaises(KeyError):
            program.apply((1,), state | {"missing": 5})
        self.assertEqual(program.fields, changes)
        program.clear()
        self.assertEqual(program.fields, changes)

    def test_mixed_bindings(self):
        for native in (True, False):
            options = ({"program_path": self.program_path} if native else
                       {"row_path": self.row_path, "object_path": self.object_path})
            engine = Accelerator.from_native(**options)
            for style in ("rows", "object"):
                op = engine.map(abs).then(neg).as_integers().emit(("x",), style=style)
                self.assertEqual(op.backend, "native" if native else "python")
                self.assertEqual(op((-4,)), encode(("x",), (-4,), style))


if __name__ == "__main__":
    unittest.main()
