"""Composition, encoding, optional native routing and identical failure semantics."""
import json
import os
from pathlib import Path
import random
import sys
import sysconfig
from tempfile import TemporaryDirectory
import unittest

from speedups.accelerator import Accelerator


def output_rows(values, names):
    rows = sorted(zip(names, values))
    return (json.dumps(rows, separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")


def output_object(values, names):
    return json.dumps(dict(zip(names, values)), ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False).encode()


def read(item, field):
    return field(item)


class Contract:
    def test_atomic_reply(self):
        names = ("green", "blue", "amber")
        fields = dict(zip(names, (17, "ready", None)))
        for style, encode in (("rows", output_rows), ("object", output_object)):
            program = self.engine.watch(read, fields).emit(names, style=style)
            first = program(names)
            self.assertEqual(first, encode((17, "ready", None), names))
            self.assertEqual(first, program(names, {}))
            stats = program.stats
            for error, changes in ((TypeError, {"green": b"bad"}), (ValueError, {"amber": 1 << 70})):
                with self.assertRaises(error):
                    program(names, changes)
                self.assertEqual(program.stats, stats)
                self.assertEqual(program.fields, fields)
            with self.assertRaises(ValueError):
                program(names[:-1], {"blue": "failed"})
            self.assertEqual(program.fields, fields)
            self.assertEqual(program(names), first)
            changed = program(names, {"blue": "雪🍊"})
            self.assertEqual(changed, encode((17, "雪🍊", None), names))
            program.clear()
            self.assertEqual(program(names), changed)
            program.reset()
            self.assertEqual(program(names), first)

    def test_aggregate_and_encode(self):
        engine = self.engine
        op = engine.watch(read, {"x": 5, "y": 21, "z": -19}).then(abs).top(2)
        order = ("x", "y", "z", "x", "y", "z")
        writer = op.emit(("one", "two"), style="object")
        self.assertEqual(writer(order), b'{"one":1,"two":4}')
        self.assertEqual(writer(order, {"z": 100}), b'{"one":2,"two":5}')
        self.assertEqual(op(order), (1, 4))
        self.assertEqual(engine.map(abs).emit(())(()), b"[]\n")
        self.assertEqual(engine.map(abs).emit((), style="object")(()), b"{}")
        with self.assertRaises(ValueError):
            op.emit(("one",))
        with self.assertRaises(ValueError):
            writer.emit(("one", "two"))
        with self.assertRaises(ValueError):
            writer.then(abs)
        with self.assertRaises(ValueError):
            writer.top(1)

    def test_multilingual_records(self):
        engine = self.engine
        rng = random.Random(2381)
        for style, encode in (("rows", output_rows), ("object", output_object)):
            names = ("line\n", "", "木", "ζ", '"""')
            values = ["\x00<>", None, -93, 1, "北", "a\\b", "?", "🥝"]
            if style == "object":
                values.extend((True, False, -(1 << 63), 2**63 - 1))
            program = engine.map(lambda x: x).emit(names, style=style)
            for _ in range(120):
                row = tuple(rng.choices(values, k=len(names)))
                self.assertEqual(program(row), encode(row, names))

    def test_validation(self):
        op = self.engine.map(abs)
        with self.assertRaises(TypeError):
            op.emit(("x", 0))
        with self.assertRaises(ValueError):
            op.emit(("x", "x"))
        with self.assertRaises(ValueError):
            op.emit((), style="html")
        writer = self.engine.objects()
        for bad in ({"x": 2**63}, {"x": -(1 << 63)-1}, {"\ud800": 1}, {"x": "\udfff"}):
            with self.assertRaises(ValueError):
                writer.encode(bad)
        for bad in ([], {1: 2}, {"x": 2.0}, {"x": []}, {"x": {}}):
            with self.assertRaises(TypeError):
                writer.encode(bad)
        writer.clear()
        self.assertEqual(writer.encode({"s": True}), b'{"s":true}')

    def test_partial_extensions(self):
        # Loading only query and output libraries must leave other engines usable.
        engine = self.engine
        query = engine.queries((2, 9), 2, lambda q, get, ask: get(q))
        self.assertEqual(query.apply({0: 5}, (1, 0)), (9, 5))
        self.assertEqual(engine.words((b"a", b"b"), 1).apply(b"a b b"), (1,))
        self.assertEqual(engine.rank((1, 2), 1).apply(()), (1,))
        self.assertEqual(engine.bounds("ab", "ab!"), (2, 2, 2, 3))


class Portable(Contract, unittest.TestCase):
    engine = Accelerator(strategy="reuse", verify=True)

    def test_structures(self):
        engine = self.engine
        self.assertEqual(engine.intervals(((1, 4), (3, 5))).active(3), 2)
        self.assertEqual(engine.ranges((2, 4, 1)).median_low(0, 3), 2)
        self.assertEqual(engine.byte_pair(9, 10).count(b"a\tb\nc\n"), (1, 2))
        with TemporaryDirectory() as root:
            p = Path(root).resolve()
            (p / "a").write_text("b")
            self.assertTrue(engine.paths(p).contains(p, "a"))
        self.assertEqual(engine.snapshots().encode({"a": 1}, {1: 5}), b'[["a",5]]\n')
        index = engine.prepare(lambda x: x * 2, lambda: (0, 2, 4),
                               lambda values, x: values[x], build_cost=4,
                               quote=lambda _: (3, 1))
        self.assertEqual(tuple(index.query(x) for x in (0, 2, 1, 0)), (0, 4, 2, 0))


class Async(unittest.IsolatedAsyncioTestCase):
    async def test_shared_load(self):
        calls = []

        async def fetch(i):
            calls.append(i)
            return i * 2

        async with Accelerator(capacity=2).fetch(fetch, ttl=10) as pool:
            self.assertEqual(await pool.get_many((1, 2, 1)), [2, 4, 2])
            self.assertEqual(await pool.get(1), 2)
            self.assertEqual(sorted(calls), [1, 2])
        with self.assertRaises(ValueError):
            Accelerator(capacity=0).fetch(fetch, ttl=10)


@unittest.skipUnless(sys.implementation.name == "cpython" and sys.platform in ("linux", "darwin")
                     and not sysconfig.get_config_var("Py_GIL_DISABLED") and all(
                         os.environ.get("SPEEDUPS_BUILD_FAST"+name) == "1"
                         for name in ("ROWS", "OBJECTS", "QUERIES")), "optional native writers")
class Native(Contract, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from speedups import fastobjects, fastqueries, fastrows
        folder = TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        root = Path(folder.name)
        cls.engine = Accelerator.from_native(
            query_path=fastqueries.build(root / "q"),
            row_path=fastrows.build(root / "r"),
            object_path=fastobjects.build(root / "o"),
            strategy="reuse", verify=True,
        )


if __name__ == "__main__":
    unittest.main()
