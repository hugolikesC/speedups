"""Contract and integration checks for the public accelerator."""
import math
from operator import add
import os
from pathlib import Path
import re
import sys
import sysconfig
from tempfile import TemporaryDirectory
import unittest

from speedups.accelerator import Accelerator, BatchStats


def inventory(i, read):
    field = read("name" + str(i))
    return read(field)


def entries():
    return dict(name0="a", name1="b", name2="c", a=5, b=5, c=7, noise=0)


class Programs(unittest.TestCase):
    def test_dependency_replacement_even_on_equal_output(self):
        op = Accelerator(strategy="reuse").watch(inventory, entries()).then(lambda x: x // 2)
        data = (0, 1, 2, 1, 0, 2, 0)
        first = op(data)
        self.assertEqual(first, (2, 2, 3, 2, 2, 3, 2))
        self.assertEqual(op.stats, BatchStats(7, 3, 2, "reuse", 0, 0, 3, 6))
        self.assertEqual(op(data, {"name1": "a"}), first)
        self.assertEqual(op.stats, BatchStats(7, 1, 0, "patch", 1, 1, 3, 6))
        self.assertEqual(op(data, {"b": 900}), first)
        self.assertEqual(op.stats.strategy, "replay")
        self.assertEqual(op.stats.evaluations, 0)
        self.assertEqual(op(data, {"a": 11}), (5, 5, 3, 5, 5, 3, 5))
        self.assertEqual(op.stats.evaluations, 2)
        self.assertEqual(op.stats.downstream, 1)
        self.assertEqual(first, (2, 2, 3, 2, 2, 3, 2))

    def test_multiple_independent_programs(self):
        fields = entries()
        op = Accelerator(verify=True).watch(inventory, fields)
        fields["c"] = 0
        op.fields["a"] = 42
        self.assertEqual(op((0, 2)), (5, 7))
        self.assertEqual(op((0, 2), {"a": 11}), (11, 7))
        fork = op.then(abs).then(lambda x: x * 2)
        self.assertEqual(fork((0, 2), {"a": -3}), (6, 14))
        fork.clear()
        self.assertEqual(fork.stats, BatchStats())
        self.assertEqual(fork((0,)), (6,))
        fork.reset()
        self.assertEqual(fork((0,)), (22,))
        op.reset()
        self.assertEqual(op((0,)), (5,))

    def test_exact_transitions_and_missing_fields(self):
        def calc(item, read):
            try:
                return read(item)
            except KeyError:
                return 6
        for strategy in ("direct", "auto", "reuse"):
            op = Accelerator(strategy=strategy, verify=True).watch(calc, {"first": 8})
            self.assertEqual(op(("first", "second")), (8, 6))
            self.assertEqual(op((), {"second": 91}), ())
            self.assertEqual(op(("first", "second")), (8, 91))
            self.assertEqual(op(("second",), {"second": 91}), (91,))
            self.assertEqual(op.stats.changed, 0)
            self.assertEqual(op(("second",), {"second": None}), (None,))

    def test_projection_and_typed_values(self):
        data = ([4, "orange"], [3], [4, "blue"])
        op = Accelerator(strategy="reuse", verify=True).map(
            lambda x: x[0] % 2, key=lambda x: x[0]).then(str, key=lambda x: x)
        self.assertEqual(op(data), ("0", "1", "0"))
        self.assertEqual(op.stats.evaluations, 2)
        self.assertEqual(op.stats.downstream, 2)
        names = Accelerator(strategy="reuse", verify=True).map(
            lambda x: (type(x).__name__, math.copysign(1, x)))
        self.assertEqual(names((1, True, 1.0, 0, 0.0, -0.0)),
                         (("int", 1.0), ("bool", 1.0), ("float", 1.0),
                          ("int", 1.0), ("float", 1.0), ("float", -1.0)))
        self.assertEqual(names.stats.evaluations, 6)

    def test_broken_projection_detected_and_state_rolled_back(self):
        def value(i, read):
            return i * read("x")
        op = Accelerator(strategy="reuse", verify=True).watch(
            value, {"x": 1}, key=lambda x: x % 2)
        self.assertEqual(op((1,)), (1,))
        before = op.stats
        with self.assertRaises(AssertionError):
            op((1, 3), {"x": 2})
        self.assertEqual(op.stats, before)
        self.assertEqual(op.fields, {"x": 1})
        self.assertEqual(op((3,)), (3,))

    def test_invalid_transformation_or_ranking_recovers(self):
        def risky(value):
            if value == 12:
                raise ArithmeticError
            return False if value == 29 else value
        for engine in (Accelerator(), Accelerator(strategy="reuse"), Accelerator(capacity=0)):
            op = engine.watch(inventory, entries()).then(risky).top(2)
            data = (0, 1, 2, 2)
            self.assertEqual(op(data), (2, 3))
            for error, value in ((ArithmeticError, 12), (TypeError, 29)):
                with self.assertRaises(error):
                    op(data, {"a": value, "c": -1})
                self.assertEqual(op.fields, entries())
                self.assertEqual(op(data), (2, 3))
            self.assertEqual(op(data, {"a": 17}), (0, 2))

    def test_reentrancy_and_truncation(self):
        for strategy in ("auto", "reuse", "direct"):
            def calc(x):
                if x == 1:
                    return op((0,))
                if x == 2:
                    return op.clear()
                if x == 3:
                    raise StopIteration
                return x
            op = Accelerator(strategy=strategy).map(calc)
            for bad in (1, 2, 3):
                with self.assertRaises(RuntimeError):
                    op((0, bad))
                self.assertEqual(op((0,)), (0,))

    def test_repeated_blocks_and_size_limit(self):
        op = Accelerator(capacity=2048).map(lambda x: 2*x).then(abs)
        values = (5, 6, 8, -4) * 256
        for items in (values, (*values[:-1], 8), (1,) * 3500, values):
            self.assertEqual(op(items), tuple(2 * abs(i) for i in items))
            self.assertLessEqual(op.stats.entries, 2048)
        direct = Accelerator(capacity=0).map(abs)
        direct(values)
        direct(values)
        self.assertEqual(direct.stats.evaluations, len(values))
        self.assertEqual(direct.stats.entries, 0)

    def test_long_request_with_small_working_set(self):
        for strategy in ("auto", "reuse"):
            engine = Accelerator(capacity=3, strategy=strategy, verify=True)
            op = engine.watch(inventory, entries()).then(abs).top(2)
            data = (0, 1, 2) * 201
            self.assertEqual(op(data), (2, 5))
            self.assertEqual(op.stats.evaluations, 3)
            self.assertEqual(op(data), (2, 5))
            self.assertEqual(op.stats.evaluations, 0)
            self.assertEqual(op(data, {"a": 74}), (0, 3))
            self.assertEqual(op.stats.evaluations, 1)
            self.assertEqual(op((0, 1)), (0, 1))
            self.assertEqual(op.stats.evaluations, 0)
            self.assertEqual(op.stats.entries, 3)

    def test_config_and_invalid_usage(self):
        for name, value, exc in (("capacity", True, TypeError), ("capacity", -1, ValueError),
                                 ("strategy", 4, TypeError), ("strategy", "", ValueError),
                                 ("verify", 1, TypeError)):
            with self.assertRaises(exc):
                Accelerator(**{name: value})
        engine = Accelerator()
        op = engine.map(abs)
        with self.assertRaises(AttributeError):
            engine.capacity = 10
        for call in (lambda: op([]), lambda: engine.map(3), lambda: op.then(1),
                     lambda: op.top(True), lambda: op((), {}), lambda: op(([1],)),
                     lambda: engine.watch(abs, {3: 1}), lambda: engine.watch(abs, {"x": []})):
            with self.assertRaises(TypeError):
                call()
        with self.assertRaises(ValueError):
            op.top(0)
        with self.assertRaises(ValueError):
            op.top(3)((1,))
        with self.assertRaises(ValueError):
            op.top(2).then(str)


class Integration(unittest.TestCase):
    def test_backends(self):
        for mode in ("direct", "auto", "reuse"):
            engine = Accelerator(strategy=mode, verify=True)
            table = (bytes(256),)
            weights = (tuple(int(i == 10) for i in range(256)),)
            lines = engine.scan(table, weights)
            self.assertEqual(lines.apply(b"a\nb\n"), (0, 2))
            self.assertEqual(lines.edit(0, 2, b""), (0, 1))
            words = engine.search(r"\bbook(\d+)")
            found = words.apply(("book17", "no", "book17"))
            self.assertEqual(found[0][0].values, ("book17", "17"))
            self.assertEqual(found[0], found[2])
            self.assertEqual(found[1], ())
            self.assertIsInstance(engine.compile("a"), re.Pattern)
            count = engine.documents(len, add).then(lambda length: length // 2)
            self.assertEqual(count.apply(b"www"), 1)
            self.assertEqual(count.apply(b"wwww"), 2)
            graph = engine.graph()
            a, b = graph.input(2), graph.input(5)
            self.assertEqual(graph.compile(graph.call(add, a, b)).apply({a: 4}), (9,))
            queries = engine.queries((7, 8), 2, lambda i, read, ask: read(i))
            self.assertEqual(queries.apply({0: 6}, (1, 0)), (8, 6))

    def _ranking(self, engine):
        self.assertEqual(engine.bounds("a🟠d", "a🐳d"), (1, 2, 1, 2))
        self.assertEqual(engine.rank((1, 3, 4), 2).apply(((0, 6),)), (0, 2))
        self.assertEqual(engine.words((b"b", b"a"), 1).apply(b"b a a"), (1,))
        words = engine.words_from_first(b"b a b", 1)
        self.assertEqual(words.apply(b"b a b"), (1,))
        self.assertEqual(words.apply(b"a b a"), (0,))
        op = engine.watch(inventory, entries()).then(abs).top(3)
        data = (0, 1, 2, 0, 1, 2)
        self.assertEqual(op(data), (2, 5, 0))
        self.assertEqual(op(data, {"a": -(10 ** 200)}), (0, 3, 2))
        self.assertEqual(op(data, {"a": 7}), (0, 2, 3))

    def test_portable(self):
        self._ranking(Accelerator(strategy="reuse", verify=True))

    @unittest.skipUnless(os.environ.get("SPEEDUPS_BUILD_FASTWORDS") == "1"
                         and sys.implementation.name == "cpython"
                         and sys.platform in ("darwin", "linux")
                         and not sysconfig.get_config_var("Py_GIL_DISABLED"), "optional local build")
    def test_native(self):
        with TemporaryDirectory() as tmp:
            paths = Accelerator.build(Path(tmp) / "native")
            self._ranking(Accelerator.from_native(*paths, strategy="reuse", verify=True))


if __name__ == "__main__":
    unittest.main()
