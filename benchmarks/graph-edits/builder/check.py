"""Exercise the builder with a minimal independent full evaluator."""
from operator import add, mul
from random import Random
import unittest

from builder import Graph


class Full:
    def __init__(self, initial, nodes, targets):
        self.inputs = list(initial)
        self.nodes = nodes
        self.targets = targets
        self.history = []

    def apply(self, edits):
        self.history.append(edits)
        for slot, value in edits.items():
            self.inputs[slot] = value
        values = self.inputs.copy()
        for fn, parents in self.nodes:
            values.append(fn(*(values[i] for i in parents)))
        return tuple(values[i] for i in self.targets)


class Mix:
    __hash__ = None

    def __call__(self, *args):
        # Bounded, deterministic outputs that depend on argument order and type.
        return sum((j + 1) * sum(map(ord, repr(v))) for j, v in enumerate(args)) % 10007


class BuilderTests(unittest.TestCase):
    def test_interleaved(self):
        g = Graph()
        unit, qty = g.input(240), g.input(3)
        subtotal = g.call(mul, unit, qty)
        old = g.plan(subtotal)
        shipping = g.input(50)
        due = g.call(add, subtotal, shipping)
        self.assertEqual(old, ((240, 3), ((mul, (0, 1)),), (2,)))
        self.assertEqual(g.plan(due, subtotal, due, qty),
                         ((240, 3, 50), ((mul, (0, 1)), (add, (3, 2))), (4, 3, 4, 1)))
        a = g.compile(Full, due, subtotal, due)
        b = g.compile(Full, due)
        self.assertEqual(a.apply({}), (770, 720, 770))
        self.assertEqual(a.apply({qty: 4, shipping: 0}), (960, 960, 960))
        self.assertEqual(a.apply({}), (960, 960, 960))
        self.assertEqual(b.apply({}), (770,))

    def test_references(self):
        g, h = Graph(), Graph()
        x, y, foreign = g.input(3), g.input(3), h.input(3)
        z = g.call(add, x, x)
        run = g.compile(Full, x, y, z)
        self.assertEqual(run.apply({}), (3, 3, 6))
        self.assertEqual(run.apply({x: 9}), (9, 3, 18))
        for bad in foreign, type(x)():
            self.assertRaises(ValueError, g.call, add, bad, x)
            self.assertRaises(ValueError, g.plan, bad)
            self.assertRaises(ValueError, g.compile, Full, x, bad)
            self.assertRaises(ValueError, run.apply, {bad: 1})
        for bad in (0, True, None, [], x.__class__):
            self.assertRaises(TypeError, g.call, add, bad)
            self.assertRaises(TypeError, g.plan, bad)
        class Impostor:
            def __hash__(self):
                return hash(x)

            def __eq__(self, other):
                return True

        self.assertRaises(TypeError, run.apply, {Impostor(): 1})
        self.assertRaises(TypeError, g.call, add, Impostor(), x)
        self.assertRaises(TypeError, g.call, 17, x)
        self.assertRaises(TypeError, run.apply, {0: 8})
        self.assertRaises(TypeError, run.apply, [(x, 8)])
        self.assertRaises(ValueError, run.apply, {z: 8})

    def test_snapshot_and_atomic_validation(self):
        g = Graph()
        x, y = g.input(None), g.input(b"")
        created = []

        def factory(*plan):
            engine = Full(*plan)
            created.append((g.input(0), engine))
            return engine

        run = g.compile(factory, y, x)
        late, engine = created[0]
        newer = g.input(7)
        self.assertEqual(run.apply({}), (b"", None))
        self.assertRaises(ValueError, run.apply, {y: 1, late: 2})
        self.assertRaises(ValueError, run.apply, {x: 1, newer: 2})
        self.assertRaises(TypeError, run.apply, {x: 1, y: True})
        self.assertEqual(engine.history, [{}])
        self.assertEqual(run.apply({}), (b"", None))
        changes = {y: b"x", x: "hi"}
        self.assertEqual(run.apply(changes), (b"x", "hi"))
        self.assertEqual(engine.history[-1], {1: b"x", 0: "hi"})
        self.assertEqual(changes, {y: b"x", x: "hi"})
        self.assertEqual(g.compile(Full, newer, late).apply({}), (7, 0))

    def test_values_and_engine(self):
        class Integer(int):
            pass

        g = Graph()
        x = g.input(0)
        run = g.compile(Full, x)
        for value in (None, b"\0", "\u03bb", 0, -(1 << 63), (1 << 63) - 1):
            self.assertEqual(run.apply({x: value}), (value,))
        for value in (True, False, Integer(4), 1.0, [], {}, bytearray()):
            self.assertRaises(TypeError, g.input, value)
            self.assertRaises(TypeError, run.apply, {x: value})
        for value in (-(1 << 63) - 1, 1 << 63):
            self.assertRaises(ValueError, g.input, value)
            self.assertRaises(ValueError, run.apply, {x: value})
        self.assertRaises(TypeError, g.compile, lambda *args: None, x)

        class Wrong(Full):
            def apply(self, edits):
                return ()

        class WrongType(Full):
            def apply(self, edits):
                return list(super().apply(edits))

        for bad in (Wrong, WrongType):
            self.assertRaises(TypeError, g.compile(bad, x).apply, {})

    def test_empty_and_deep(self):
        g = Graph()
        self.assertEqual(g.plan(), ((), (), ()))
        self.assertEqual(g.compile(Full).apply({}), ())
        one = g.call(lambda: 1)
        top = one
        for i in range(2500):
            top = g.call(add, one, top)
        self.assertEqual(g.compile(Full, top).apply({}), (2501,))

    def test_generated(self):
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
            runner = graph.compile(Full, *(refs[i] for i in targets))
            history = []
            for step in range(20):
                updates = {i: rng.choice(values) for i in sources if step and not rng.randrange(3)}
                sources.update(updates)
                # Recompute by declaration index, independent of the integer layout.
                model = sources.copy()
                for i, args in calls.items():
                    model[i] = mix(*(model[j] for j in args))
                expected = tuple(model[i] for i in targets)
                actual = runner.apply({refs[i]: value for i, value in updates.items()})
                self.assertEqual(actual, expected)
                history.append((actual, expected))
            for actual, expected in history:
                self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
