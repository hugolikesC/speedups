"""Offline regression tests for dependency-sensitive replay on synthetic data."""

from contextlib import ExitStack
import unittest

from replay import InvalidWorkflow, Node, ReplayConflict, ReplayMiss, Store, run


def diamond(a="a", revision="1", swap=False):
    nodes = [Node("doc", "source", revision, {"value": {"a": a, "b": "b"}})]
    for name in ("a", "b"):
        nodes.append(Node(name, "field", "1", {"key": name}, {"doc": "doc"}))
        nodes.append(Node("f" + name, "format_field", "1", {}, {"data": name}, True))
    left, right = ("fb", "fa") if swap else ("fa", "fb")
    nodes.append(Node("out", "join", "1", {}, {"left": left, "right": right}, True))
    return nodes


class ReplayTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.db = stack.enter_context(Store(":memory:"))
        self.calls = []

        def format_field(params, inputs):
            self.calls.append(inputs["data"])
            return {"text": inputs["data"]}

        self.handlers = {
            "source": lambda p, x: p["value"],
            "field": lambda p, x: x["doc"][p["key"]],
            "format_field": format_field,
            "join": lambda p, x: [x["left"], x["right"]],
        }

    def invoke(self, nodes, mode="update", **kw):
        return run(nodes, self.handlers, self.db, mode=mode, **kw)

    def replay(self, nodes, **kw):
        return run(nodes, {}, self.db, mode="replay", **kw)

    def test_explicit_modes(self):
        nodes = diamond()
        with self.assertRaises(TypeError):
            run(nodes, self.handlers, self.db)
        fresh = self.invoke(nodes, "fresh")
        self.assertCountEqual(fresh.executed, fresh.outputs)
        with self.assertRaises(ReplayMiss):
            self.invoke(nodes, "replay")
        self.assertEqual(len(self.calls), 2)
        self.invoke(nodes, "record")
        self.assertCountEqual(self.invoke(nodes, "record").executed, fresh.outputs)
        self.assertCountEqual(self.invoke(nodes, "fresh").executed, fresh.outputs)
        replayed = self.replay(nodes)
        self.assertEqual(replayed.outputs, fresh.outputs)
        self.assertCountEqual(replayed.hits, fresh.outputs)
        self.assertEqual(replayed.executed, ())
        self.assertEqual(len(self.calls), 8)

    def test_diamond_propagates_only_changed_values(self):
        original = self.invoke(diamond())
        revision = self.invoke(diamond(revision="2"))
        self.assertEqual(revision.executed, ("doc",))
        self.assertNotEqual(revision.keys["doc"], original.keys["doc"])
        self.assertEqual(revision.keys["out"], original.keys["out"])
        changed = self.invoke(diamond(a="A"))
        self.assertCountEqual(changed.executed, ["doc", "a", "b", "fa", "out"])
        self.assertEqual(changed.hits, ("fb",))
        self.assertEqual(changed.outputs["out"], [{"text": "A"}, {"text": "b"}])
        self.assertEqual(self.invoke(diamond()).executed, ())
        self.assertEqual(self.replay(diamond()).outputs, original.outputs)

    def test_dependency_binding_survives_reordering(self):
        old = self.invoke(diamond())
        self.assertEqual(self.replay(diamond()[::-1]).keys, old.keys)
        swapped = self.invoke(diamond(swap=True))
        self.assertEqual(swapped.executed, ("out",))
        self.assertEqual(swapped.outputs["out"], old.outputs["out"][::-1])

    def test_pipeline_identity(self):
        params = {"value": ["a", "b"], "options": {"round": "down", "n": 1}}
        old = self.invoke([Node("x", "source", "1", params)])
        reordered = {"options": {"n": 1, "round": "down"}, "value": ["a", "b"]}
        renamed = Node("y", "source", "1", reordered)
        self.assertEqual(self.replay([renamed]).keys["y"], old.keys["x"])
        marked = Node("x", "source", "1", params, checkpoint=True)
        self.assertEqual(self.replay([marked]).keys, old.keys)
        for candidate in (
            Node("x", "other", "1", params),
            Node("x", "source", "2", params),
            Node("x", "source", "1", dict(params, value=["b", "a"])),
            Node("x", "source", "1", dict(params, options={"round": "up", "n": 1})),
            Node("x", "source", "1", dict(params, options={"round": "down", "n": True})),
        ):
            with self.subTest(candidate=candidate), self.assertRaises(ReplayMiss):
                self.replay([candidate])
        with self.assertRaises(ReplayMiss):
            self.replay([renamed], namespace="isolated")

    def test_target_pruning_and_checkpoint_selection(self):
        subset = self.invoke(diamond(), targets=["fa"])
        self.assertCountEqual(subset.outputs, ["doc", "a", "fa"])
        self.assertEqual(self.calls, ["a"])
        with self.assertRaises(ReplayMiss):
            self.replay(diamond())
        self.invoke(diamond())
        warm = self.invoke(diamond(), cache="checkpoints")
        self.assertCountEqual(warm.executed, ["doc", "a", "b"])
        self.assertCountEqual(warm.hits, ["fa", "fb", "out"])
        self.assertCountEqual(self.calls, ["a", "b"])

    def test_checkpoint_only_record_skips_intermediate_storage(self):
        self.invoke(diamond(), "record", cache="checkpoints")
        with self.assertRaises(ReplayMiss):
            self.replay(diamond(), targets=["doc"])
        self.assertCountEqual(self.invoke(diamond()).hits, ["fa", "fb", "out"])

    def test_reject_invalid_graph_before_replay(self):
        def edge(a, b):
            return Node(a, "format_field", "1", {}, {"data": b}, True)

        for nodes in ([edge("x", "y")], [edge("x", "x")],
                      [edge("x", "y"), edge("y", "x")], [diamond()[0]] * 2):
            with self.subTest(nodes=nodes), self.assertRaises(InvalidWorkflow):
                self.replay(nodes)
        with self.assertRaises(InvalidWorkflow):
            self.replay(diamond(), targets=["unknown"])

    def test_failed_run_leaves_no_partial_records(self):
        def fail(p, x):
            raise RuntimeError("fixture failed")

        self.handlers["join"] = fail
        for mode in ("record", "update"):
            self.calls.clear()
            with self.assertRaisesRegex(RuntimeError, "fixture failed"):
                self.invoke(diamond(), mode)
            self.assertCountEqual(self.calls, ["a", "b"])
            with self.assertRaises(ReplayMiss):
                self.replay(diamond(), targets=["doc"])

    def test_conflicting_rerecord_rolls_back_new_inputs(self):
        original = self.invoke(diamond())
        self.handlers["format_field"] = lambda p, x: {"text": "changed"}
        with self.assertRaises(ReplayConflict):
            self.invoke(diamond(revision="2"), "record")
        with self.assertRaises(ReplayMiss):
            self.replay(diamond(revision="2"), targets=["doc"])
        self.assertEqual(self.replay(diamond()).outputs, original.outputs)

    def test_mutation_cannot_rewrite_inputs_or_committed_values(self):
        def mutate(p, x):
            p["list"].append(3)
            x["data"].append(2)
            return x["data"]

        self.handlers["mutate"] = mutate
        params = {"list": []}
        nodes = [Node("s", "source", "1", {"value": [1]}),
                 Node("m", "mutate", "1", params, {"data": "s"})]
        result = self.invoke(nodes)
        self.assertEqual(params, {"list": []})
        self.assertEqual(result.outputs, {"s": [1], "m": [1, 2]})
        result.outputs["m"].clear()
        self.assertEqual(self.replay(nodes).outputs["m"], [1, 2])

    def test_bytes_have_distinct_identity_from_equivalent_json_text(self):
        raw = b'{"a":1}'
        self.handlers["echo"] = lambda p, x: p
        self.handlers["combine"] = lambda p, x: x["a"] + p + x["b"]
        nodes = [Node("raw", "echo", "1", raw), Node("obj", "echo", "1", {"a": 1}),
                 Node("both", "combine", "1", b"\xff", {"a": "raw", "b": "raw"})]
        result = self.invoke(nodes)
        self.assertNotEqual(result.keys["raw"], result.keys["obj"])
        self.assertEqual(self.replay(nodes).outputs,
                         {"raw": raw, "obj": {"a": 1}, "both": raw + b"\xff" + raw})

    def test_non_json_at_both_boundaries(self):
        self.handlers["source"] = lambda p, x: self.fail("invalid input reached a handler")
        for bad in ((1,), {1: "a"}, float("nan"), float("inf"), "\ud800", b"nested"):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                self.invoke([Node("x", "source", "1", {"value": [bad]})])
            self.handlers["bad"] = lambda p, x: [bad]
            with self.subTest(output=bad), self.assertRaises(ValueError):
                self.invoke([Node("x", "bad", "1", {})])


if __name__ == "__main__":
    unittest.main()
