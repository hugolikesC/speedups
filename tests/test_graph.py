"""Independent checks of both public calculation graph interfaces."""
from operator import add, mul
from random import Random
import unittest

from speedups.graph import EditGraph, Graph


class Mix:
    __hash__ = None

    def __call__(self, *args):
        return sum((j + 1) * sum(map(ord, repr(v))) for j, v in enumerate(args)) % 10007


class GraphTests(unittest.TestCase):
    def test_interleaved_and_independent(self):
        g = Graph()
        price, quantity = g.input(240), g.input(3)
        subtotal = g.call(mul, price, quantity)
        old = g.plan(subtotal)
        a = g.compile(subtotal)
        shipping = g.input(50)
        due = g.call(add, subtotal, shipping)
        self.assertEqual(old, ((240, 3), ((mul, (0, 1)),), (2,)))
        self.assertEqual(g.plan(due, subtotal, due, quantity),
                         ((240, 3, 50), ((mul, (0, 1)), (add, (3, 2))), (4, 3, 4, 1)))
        b = g.compile(due, subtotal, due)
        self.assertEqual(b.apply({}), (770, 720, 770))
        self.assertEqual(b.apply({quantity: 4, shipping: 0}), (960, 960, 960))
        self.assertEqual(b.apply({price: 250}), (1000, 1000, 1000))
        self.assertEqual(a.apply({}), (720,))
        self.assertRaises(ValueError, a.apply, {price: 1, shipping: 9})
        self.assertEqual(a.apply({}), (720,))

    def test_references(self):
        g = Graph()
        x, y = g.input(3), g.input(3)
        other = Graph().input(3)
        z = g.call(add, x, x)
        run = g.compile(x, y, z)
        self.assertEqual(run.apply({}), (3, 3, 6))
        self.assertEqual(run.apply({x: 9}), (9, 3, 18))
        for bad in (other, type(x)()):
            self.assertRaises(ValueError, g.call, add, bad, x)
            self.assertRaises(ValueError, g.plan, bad)
            self.assertRaises(ValueError, g.compile, x, bad)
            self.assertRaises(ValueError, run.apply, {bad: 1})
        for bad in (0, True, None, [], x.__class__):
            self.assertRaises(TypeError, g.call, add, bad)
            self.assertRaises(TypeError, g.plan, bad)
        self.assertRaises(TypeError, g.call, 17, x)
        self.assertRaises(TypeError, run.apply, {0: 8})
        self.assertRaises(TypeError, run.apply, [(x, 8)])
        self.assertRaises(ValueError, run.apply, {x: 8, z: 1})
        self.assertEqual(run.apply({}), (9, 3, 18))

    def test_plain_values_and_rejected_batches(self):
        class Integer(int):
            pass

        g = Graph()
        x, y = g.input(0), g.input(None)
        run = g.compile(x, g.call(lambda value: value, y))
        self.assertEqual(run.apply({}), (0, None))
        for value in (b"", "", b"\0", "\u03bb", 0, -(1 << 63), (1 << 63) - 1, None):
            self.assertEqual(run.apply({y: value}), (0, value))
        for value in (True, False, Integer(4), 1.0, [], {}, bytearray()):
            self.assertRaises(TypeError, g.input, value)
            self.assertRaises(TypeError, run.apply, {x: 5, y: value})
        for value in (-(1 << 63) - 1, 1 << 63):
            self.assertRaises(ValueError, g.input, value)
            self.assertRaises(ValueError, run.apply, {x: 6, y: value})
        self.assertEqual(run.apply({y: "fresh"}), (0, "fresh"))

    def test_raw_indices_checked_before_updates(self):
        run = EditGraph((2, 3), ((mul, (0, 1)),), (2, 0, 2))
        self.assertEqual(run.apply({}), (6, 2, 6))
        for k in (-1, 2, 3, 1 << 80):
            self.assertRaises(IndexError, run.apply, {0: 19, k: 11})
        for k in ("1", None, True, 1.0):
            self.assertRaises(TypeError, run.apply, {0: 19, k: 11})
        self.assertRaises(TypeError, run.apply, [(0, 3)])
        self.assertEqual(run.apply({1: 5}), (10, 2, 10))

    def test_empty_unreachable_and_long_chain(self):
        g = Graph()
        self.assertEqual(g.plan(), ((), (), ()))
        self.assertEqual(g.compile().apply({}), ())
        top = x = g.input(0)
        one = g.call(lambda: 1)

        def unexpected(value):
            raise AssertionError("called an unreachable operation")

        g.call(unexpected, x)
        for _ in range(4100):
            top = g.call(add, one, top)
        run = g.compile(one, top)
        self.assertEqual(run.apply({}), (1, 4100))
        self.assertEqual(run.apply({x: -1}), (1, 4099))

    def test_interrupted_updates_disable_both_runners(self):
        def fail(x):
            if x == 1:
                raise LookupError("broken")
            if x == 2:
                raise StopIteration
            if x == 3:
                return run.apply({})[0]
            return x

        g = Graph()
        x = g.input(0)
        y = g.call(fail, g.call(lambda v: v, x))
        for raw in (False, True):
            for value, problem in ((1, LookupError), (2, StopIteration), (3, RuntimeError)):
                run = EditGraph(*g.plan(y)) if raw else g.compile(y)
                key = 0 if raw else x
                saved = run.apply({})
                self.assertRaises(problem, run.apply, {key: value})
                self.assertRaises(RuntimeError, run.apply, {})
                self.assertRaises(RuntimeError, run.apply, {key: 4})
                self.assertEqual(saved, (0,))
        self.assertEqual(g.compile(y).apply({}), (0,))

    def test_varying_descendant_sets(self):
        def total(*values):
            return sum(values)

        lengths = (120, 120, 10, 11, 104, 105, 12, 13)
        nodes = []
        for i in range(120):
            prior = (9 + i - 1,) if i else ()
            parents = tuple(k for k, n in enumerate(lengths) if n == 120 - i)
            nodes.append((total, prior + parents))
        values = [0] * 9
        run = EditGraph(tuple(values), tuple(nodes), (128, 8, 128))
        self.assertEqual(run.apply({}), (0, 0, 0))
        for keys in ((0,), (1,), (2, 6), (7, 2), (2, 7), (0,), (2,), (3,), (3,), (4,),
                     (4, 2), (5,), (8,), (4,), tuple(range(8)), tuple(reversed(range(8)))):
            edits = {i: values[i] + 1 for i in keys}
            for i, v in edits.items():
                values[i] = v
            subtotal = sum(values[:8])
            self.assertEqual(run.apply(edits), (subtotal, values[8], subtotal))

    def test_generated_against_full_declaration_order(self):
        rng, mix = Random(28531), Mix()
        values = [None, b"\xff", b"", "", "x", 0, -1, 47]
        for _ in range(120):
            graph = Graph()
            refs, sources, calls = [], {}, {}
            for i in range(rng.randrange(1, 48)):
                if rng.randrange(3) == 0:
                    sources[i] = rng.choice(values)
                    refs.append(graph.input(sources[i]))
                else:
                    args = tuple(rng.randrange(i) for _ in range(rng.randrange(5))) if i else ()
                    calls[i] = args
                    refs.append(graph.call(mix, *(refs[j] for j in args)))
            targets = [rng.randrange(len(refs)) for _ in range(rng.randrange(15))]
            outputs = tuple(refs[i] for i in targets)
            runner = graph.compile(*outputs)
            raw = EditGraph(*graph.plan(*outputs))
            slots = {i: k for k, i in enumerate(sources)}
            history = []
            edits = {}
            for step in range(20):
                updates = {i: rng.choice(values) for i in sources if step and not rng.randrange(3)}
                sources.update(updates)
                model = sources.copy()
                for i, args in calls.items():
                    model[i] = mix(*(model[j] for j in args))
                expected = tuple(model[i] for i in targets)
                edits.clear()
                edits.update((refs[i], v) for i, v in updates.items())
                actual = runner.apply(edits)
                indexed = raw.apply({slots[i]: v for i, v in updates.items()})
                for answer in (actual, indexed):
                    self.assertIs(type(answer), tuple)
                    self.assertEqual(answer, expected)
                    history.append((answer, expected))
            for actual, expected in history:
                self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
