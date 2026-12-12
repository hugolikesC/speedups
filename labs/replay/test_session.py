"""Deterministic differential checks for incremental data pipelines."""

from contextlib import ExitStack
from random import Random
import unittest

from replay import InvalidWorkflow, Node, ReplayMiss, Session, Store


def node(i, parents=(), bias=0, op="sum", version="1"):
    lanes = {str(k): str(parent) for k, parent in enumerate(parents)}
    return Node(str(i), op, version, {"bias": bias}, lanes)


def interpret(edges, specs):
    """Recompute from raw arrays in construction order, independent of Session."""
    values = []
    for parents, (bias, op, _) in zip(edges, specs):
        total = bias
        for k, parent in enumerate(parents):
            weight = k + 1 if op == "weighted" else 1
            total += weight * values[parent]
        values.append(total % 7)
    return {str(i): {"items": [v]} for i, v in enumerate(values)}


class SessionTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.db = stack.enter_context(Store(":memory:"))
        self.calls = 0

        def fold(params, inputs, weighted=False):
            self.calls += 1
            total = sum((1 + int(k) * weighted) * v["items"][0] for k, v in inputs.items())
            return {"items": [(params["bias"] + total) % 7]}

        def fail(params, inputs):
            raise RuntimeError("synthetic failure")

        self.handlers = {"sum": fold, "weighted": lambda p, x: fold(p, x, True), "fail": fail}
        self.chain = [node(2, [1]), node(1, [0], 2), node(0, bias=1)]

    def test_overlapping_edits_cancel_before_grandchild(self):
        s = Session(self.chain, self.handlers, self.db)
        self.assertEqual(self.calls, 0)
        s.apply([], mode="update")
        edited = s.apply([node(1, [0], 1), node(0, bias=2)], mode="update")
        self.assertCountEqual(edited.visited, ["0", "1"])
        self.assertEqual(edited.changed, ("0",))
        self.assertEqual(s.output("2"), {"items": [3]})
        same = s.apply([node(0, bias=2, version="2")], mode="update")
        self.assertEqual(same.visited, ("0",))
        self.assertEqual(same.changed, ())

    def test_snapshots_and_replay(self):
        s = Session(self.chain, self.handlers, self.db)
        s.apply([], mode="update")
        original = s.outputs()
        s.output("0")["items"].append(99)
        snapshot = s.outputs()
        snapshot["1"]["items"].clear()
        snapshot.clear()
        self.assertEqual(s.outputs(), original)
        copy = Session(self.chain, {}, self.db)
        change = copy.apply([], mode="replay")
        self.assertEqual(change.executed, ())
        self.assertCountEqual(change.hits, original)
        self.assertEqual(copy.outputs(), original)
        s.apply([node(1, [0], 3)], mode="update")
        self.assertEqual(s.output("2"), {"items": [4]})
        self.assertEqual(copy.outputs(), original)

    def test_failure_preserves_definitions_and_previous_state(self):
        s = Session(self.chain, self.handlers, self.db)
        s.apply([], mode="update")
        old = s.outputs()
        replacement = node(0, bias=6)
        with self.assertRaisesRegex(RuntimeError, "synthetic failure"):
            s.apply([replacement, node(1, [0], op="fail")], mode="update")
        self.assertEqual(s.outputs(), old)
        with self.assertRaises(ReplayMiss):
            s.apply([replacement], mode="replay")
        self.assertEqual(s.outputs(), old)
        for invalid in (node(1, []), node(7), node(1, [2])):
            with self.subTest(node=invalid), self.assertRaises(InvalidWorkflow):
                s.apply([invalid], mode="update")
        self.assertEqual(s.outputs(), old)
        success = s.apply([replacement], mode="update")
        self.assertCountEqual(success.changed, old)
        self.assertEqual(s.output("2"), {"items": [1]})
        restored = s.apply([node(0, bias=1)], mode="replay")
        self.assertEqual(restored.executed, ())
        self.assertEqual(s.outputs(), old)

    def test_null_is_replayable_and_false_differs_from_zero(self):
        self.handlers["literal"] = lambda p, x: p["value"]

        def literal(value):
            return Node("x", "literal", "1", {"value": value})

        s = Session([literal(None)], self.handlers, self.db)
        s.apply([], mode="update")
        for value in (False, 0):
            self.assertEqual(s.apply([literal(value)], mode="update").changed, ("x",))
            self.assertIs(type(s.output("x")), type(value))
        self.assertEqual(s.apply([literal(None)], mode="replay").hits, ("x",))
        self.assertIsNone(s.output("x"))

    def test_random_edits_against_full_recomputation(self):
        rng = Random(61731)
        for n in (3, 5, 8, 11, 16):
            edges = [rng.sample(range(i), rng.randrange(min(i, 4) + 1)) for i in range(n)]
            specs = [[rng.randrange(7), "sum", "1"] for _ in range(n)]

            def build(i):
                return node(i, edges[i], *specs[i])

            graph = [build(i) for i in range(n)]
            rng.shuffle(graph)
            s = Session(graph, self.handlers, self.db, namespace="case-" + str(n))
            s.apply([], mode="update")
            old = interpret(edges, specs)
            self.assertEqual(s.outputs(), old)
            for step in range(32):
                with self.subTest(size=n, step=step):
                    targets = rng.sample(range(n), rng.randint(1, min(5, n)))
                    for i in targets:
                        choice = rng.randrange(3)
                        if choice == 0:
                            specs[i][0] += rng.randint(1, 7)
                        elif choice == 1:
                            specs[i][1] = "weighted" if specs[i][1] == "sum" else "sum"
                        else:
                            specs[i][2] = str(step + 2)
                    expected = interpret(edges, specs)
                    changed = {k for k in old if old[k] != expected[k]}
                    visited = {str(i) for i in targets}
                    for i, parents in enumerate(edges):
                        if any(str(parent) in changed for parent in parents):
                            visited.add(str(i))
                    before = self.calls
                    update = s.apply([build(i) for i in targets], mode="update")
                    self.assertEqual(s.outputs(), expected)
                    self.assertCountEqual(update.changed, changed)
                    self.assertCountEqual(update.visited, visited)
                    self.assertCountEqual(update.executed + update.hits, visited)
                    self.assertEqual(self.calls - before, len(update.executed))
                    old = expected


if __name__ == "__main__":
    unittest.main()
