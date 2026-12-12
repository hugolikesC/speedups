"""In-memory dependency planner checks. Run with python3 -B -m unittest test_planning."""

import math
import unittest
from dataclasses import FrozenInstanceError
from itertools import combinations

if __package__:
    from .planning import Node, build_plan
else:
    from planning import Node, build_plan


class PlanningTests(unittest.TestCase):
    def test_empty_plan_and_targets(self):
        plan = build_plan(iter(()))
        self.assertEqual(plan.order, ())
        self.assertEqual(plan.sinks, ())
        self.assertEqual(plan.levels, ())
        self.assertEqual(plan.critical_path, ())
        self.assertEqual(plan.critical_duration, 0.0)
        self.assertEqual(plan.nodes, {})
        self.assertEqual(plan.children, {})
        self.assertEqual(plan.downstream, {})
        self.assertEqual(build_plan([Node("a")]).for_targets([]), plan)
        self.assertEqual(plan.for_targets(()), plan)
        with self.assertRaisesRegex(ValueError, "unknown target"):
            plan.for_targets(["missing"])

    def test_forward_references_diamond_and_independent_work(self):
        plan = build_plan([
            Node("report", ("facts", "summary"), 1.25),
            Node("facts", ("source",), 2.5),
            Node("source", duration=0.25),
            Node("summary", ("source",), 3.5),
            Node("index", duration=4),
        ])
        self.assertEqual(plan.order, ("source", "facts", "summary", "report", "index"))
        self.assertEqual(plan.levels, (("source", "index"), ("facts", "summary"), ("report",)))
        self.assertEqual(plan.children, {
            "source": ("facts", "summary"), "facts": ("report",),
            "summary": ("report",), "report": (), "index": (),
        })
        self.assertEqual(plan.downstream, {
            "source": 5, "facts": 3.75, "summary": 4.75, "report": 1.25, "index": 4,
        })
        self.assertEqual(plan.critical_path, ("source", "summary", "report"))
        self.assertEqual(plan.critical_duration, 5)

    def test_longer_by_duration_can_be_shorter_by_edges(self):
        plan = build_plan([
            Node("request"), Node("fetch", ("request",), 10),
            Node("parse", ("request",)), Node("format", ("parse",)),
            Node("response", ("fetch", "format"), 0),
        ])
        self.assertEqual(plan.critical_path, ("request", "fetch", "response"))
        self.assertEqual(plan.critical_duration, 11)
        self.assertEqual(plan.levels[-1], ("response",))
        self.assertEqual(plan.downstream["parse"], 2)

    def test_ties_include_zero_duration_sources_and_sinks(self):
        plan = build_plan([
            Node("z", duration=0), Node("a", duration=0),
            Node("right", ("z",), 0), Node("left", ("z",), 0),
        ])
        self.assertEqual(plan.critical_path, ("z", "right"))
        self.assertEqual(plan.critical_duration, 0)
        self.assertEqual(plan.children["z"], ("right", "left"))

    def test_plan_equality_respects_declaration_order_across_depths(self):
        x, y, z = Node("x"), Node("y"), Node("z", ("y",))
        sink = Node("sink", ("x", "z"))
        first = build_plan((x, y, z, sink))
        second = build_plan((z, x, y, sink))
        self.assertEqual(first.sinks, second.sinks)
        self.assertEqual(first.nodes, second.nodes)  # Mapping equality ignores order.
        self.assertEqual(first.order, second.order)
        self.assertEqual(first.levels, second.levels)
        self.assertEqual(first.critical_path, second.critical_path)
        self.assertNotEqual(first, second)
        self.assertEqual(len({first, second, build_plan((x, y, z, sink))}), 2)

        # On one worker, critical priority starts y first. The remaining
        # two jobs then tie and must follow the original declaration.
        def tie_winner(plan):
            return min(("x", "z"), key=lambda n: (-plan.downstream[n], plan.rank[n]))

        self.assertEqual(tie_winner(first), "x")
        self.assertEqual(tie_winner(second), "z")

    def test_targets_share_inputs_and_recompute_priorities(self):
        plan = build_plan([
            Node("fetch", duration=2), Node("slow", ("fetch",), 20),
            Node("first", ("fetch",)), Node("second", ("first",)),
            Node("also", ("fetch",)), Node("extra"),
        ])
        sub = plan.for_targets(name for name in ("also", "second", "also"))
        self.assertEqual(tuple(sub.nodes), ("fetch", "first", "second", "also"))
        self.assertEqual(sub.children["fetch"], ("first", "also"))
        self.assertEqual(sub.critical_path, ("fetch", "first", "second"))
        self.assertEqual(sub.downstream["fetch"], 4)
        self.assertEqual(plan.downstream["fetch"], 22)
        self.assertEqual(sub.for_targets(["fetch"]).order, ("fetch",))
        self.assertEqual(plan.for_targets(plan.nodes), plan)
        with self.assertRaisesRegex(ValueError, "unknown target"):
            plan.for_targets(("fetch", "unknown"))

    def test_selection_preserves_insertion_order_independent_of_request_order(self):
        plan = build_plan([
            Node("join", ("seed",)), Node("z"), Node("seed"), Node("a"), Node("unused"),
        ])
        left = plan.for_targets(["a", "join", "z", "join"])
        right = plan.for_targets(["z", "join", "a"])
        self.assertEqual(left, right)
        self.assertEqual(tuple(left.nodes), ("join", "z", "seed", "a"))
        self.assertEqual(left.order, ("z", "seed", "join", "a"))
        self.assertEqual(left.levels, (("z", "seed", "a"), ("join",)))
        self.assertEqual(left.critical_path, ("seed", "join"))

    def test_sparse_selection_skips_unrelated_names(self):
        class Unrelated(str):
            hash_calls = 0

            def __hash__(self):
                Unrelated.hash_calls += 1
                return super().__hash__()

        plan = build_plan([
            Node("target", ("right", "left")),
            *(Node(Unrelated(str(i))) for i in range(4092)),
            Node("left", ("source",)), Node("source"), Node("right", ("source",)),
        ])
        self.assertEqual(plan.rank["source"], 4094)
        Unrelated.hash_calls = 0
        sub = plan.for_targets(["target"])
        self.assertEqual(Unrelated.hash_calls, 0)
        self.assertEqual(sub.rank, {"target": 0, "left": 1, "source": 2, "right": 3})
        self.assertEqual(sub.children["source"], ("left", "right"))
        self.assertEqual(sub.critical_path, ("source", "left", "target"))
        self.assertEqual(sub.for_targets(["right"]).rank, {"source": 0, "right": 1})

    def test_whole_selection_reuses_plan_after_validating_all_names(self):
        plan = build_plan([Node("b", ("a",)), Node("a")])
        self.assertIs(plan.for_targets(["b", "b"]), plan)
        self.assertIs(plan.for_targets(iter(plan.nodes)), plan)
        with self.assertRaisesRegex(ValueError, "unknown target"):
            plan.for_targets(iter(("a", "b", "unknown")))

    def test_explicit_sinks_cover_whole_dag_without_traversing_ancestors(self):
        class Ancestor(str):
            hash_calls = 0

            def __hash__(self):
                Ancestor.hash_calls += 1
                return super().__hash__()

        source = Ancestor("root")
        plan = build_plan([Node("z", (source,)), Node(source), Node("isolated"),
                           Node("a", (source,))])
        self.assertEqual(plan.sinks, ("z", "isolated", "a"))
        Ancestor.hash_calls = 0
        self.assertIs(plan.for_targets(["isolated", "a", "z", "z"]), plan)
        self.assertEqual(Ancestor.hash_calls, 0)
        # An extra non-sink target cannot substitute for the omitted sink.
        sub = plan.for_targets(["a", "z", "root"])
        self.assertEqual(sub.sinks, ("z", "a"))
        self.assertNotIn("isolated", sub.nodes)

    def test_snapshots_and_frozen_nested_values(self):
        parents = ["source"]
        task = Node("report", parents)
        nodes = [task, Node("source")]
        plan = build_plan(iter(nodes))
        parents.clear()
        nodes.clear()
        self.assertEqual(task.deps, ("source",))
        self.assertEqual(plan.order, ("source", "report"))
        with self.assertRaises(FrozenInstanceError):
            task.duration = 2
        with self.assertRaises(FrozenInstanceError):
            plan.order = ()
        for mapping in (plan.nodes, plan.rank, plan.children, plan.downstream):
            with self.assertRaises(TypeError):
                mapping["source"] = None
        with self.assertRaises(TypeError):
            plan.children["source"][0] = "other"
        with self.assertRaises(TypeError):
            plan.levels[0][0] = "other"

    def test_invalid_names_and_edges(self):
        for bad in ("", "  ", 1, None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    Node(bad)
                with self.assertRaises(ValueError):
                    Node("root", [bad])
        with self.assertRaisesRegex(ValueError, "itself"):
            Node("a", ["a"])
        with self.assertRaisesRegex(ValueError, "duplicate prerequisite"):
            Node("a", ["b", "b"])
        with self.assertRaisesRegex(ValueError, "duplicate node"):
            build_plan([Node("a"), Node("a")])
        with self.assertRaisesRegex(ValueError, "unknown prerequisite"):
            build_plan([Node("output", ["absent"])])
        with self.assertRaises(TypeError):
            build_plan([None])
        with self.assertRaises(TypeError):
            build_plan("")

    def test_reject_bare_strings_without_splitting_names(self):
        plan = build_plan([Node("a"), Node("b")])
        for text in ("ab", "", b"ab"):
            with self.subTest(text=text):
                with self.assertRaises(TypeError):
                    Node("step", text)
                with self.assertRaises(TypeError):
                    plan.for_targets(text)

    def test_invalid_estimates_and_overflow(self):
        for bad in (-0.25, math.inf, -math.inf, math.nan, 10**500):
            with self.assertRaises(ValueError):
                Node("a", duration=bad)
        for bad in (True, False, "1", None):
            with self.assertRaises(TypeError):
                Node("a", duration=bad)
        with self.assertRaisesRegex(ValueError, "overflows"):
            build_plan([Node("a", duration=1e308), Node("b", ("a",), 1e308)])

    def test_cycle_witness_excludes_blocked_descendants(self):
        with self.assertRaisesRegex(ValueError, r"^dependency cycle: c -> a -> b -> c$"):
            build_plan([
                Node("blocked", ("c",)), Node("a", ("root", "c")),
                Node("b", ("a",)), Node("c", ("b",)), Node("root"),
            ])

    def test_large_depth_is_iterative(self):
        size = 2048
        tasks = [Node(str(i), (str(i-1),) if i else ()) for i in range(size)]
        plan = build_plan(reversed(tasks))
        self.assertEqual(len(plan.levels), size)
        self.assertEqual(plan.critical_duration, size)
        self.assertEqual(plan.critical_path, tuple(str(i) for i in range(size)))
        self.assertEqual(plan.for_targets([str(size-1)]), plan)
        tasks[0] = Node("0", (str(size-1),))
        with self.assertRaisesRegex(ValueError, "cycle"):
            build_plan(tasks)

    def test_all_four_vertex_forward_dags_against_path_enumeration(self):
        # Every subset of the six edges in a fixed acyclic orientation.
        names = ("a", "b", "c", "d")
        possible = tuple(combinations(names, 2))
        insertion = ("d", "b", "c", "a")
        for mask in range(1 << len(possible)):
            edges = {e for i, e in enumerate(possible) if mask & (1 << i)}
            deps = {v: tuple(u for u in names if (u, v) in edges) for v in names}
            for costs in ((0, 0, 0, 0), (1, 1, 1, 1), (3, 7, 0.5, 2)):
                cost = dict(zip(names, costs))
                plan = build_plan(Node(v, deps[v], cost[v]) for v in insertion)
                pending = set(names)
                for v in plan.order:
                    ready = [u for u in insertion if u in pending and not pending.intersection(deps[u])]
                    self.assertEqual(v, ready[0])
                    pending.remove(v)
                self.assertFalse(pending)

                # Enumerate all increasing paths without consulting planner edges.
                paths = [
                    path for size in range(1, 5) for path in combinations(names, size)
                    if all(e in edges for e in zip(path, path[1:]))
                ]
                def score(path):
                    return sum(cost[v] for v in path)

                leaves = {v for v in names if not any(u == v for u, _ in edges)}
                for v in names:
                    self.assertEqual(plan.downstream[v], max(score(p) for p in paths if p[0] == v))
                    depth = max(len(p)-1 for p in paths if p[-1] == v)
                    self.assertIn(v, plan.levels[depth])
                chains = [p for p in paths if not deps[p[0]] and p[-1] in leaves]
                best = min(chains, key=lambda p: (-score(p), tuple(map(insertion.index, p))))
                self.assertEqual(plan.critical_path, best)
                self.assertEqual(plan.critical_duration, score(best))
                if costs == (1, 1, 1, 1):
                    # Exercise the same selections on both sides of the
                    # dense-scan crossover by appending unrelated tasks.
                    padded = build_plan([*plan.nodes.values(), *(Node(str(i)) for i in range(16))])
                    for size in range(5):
                        for targets in combinations(names, size):
                            needed = {v for path in paths if path[-1] in targets for v in path}
                            sub = plan.for_targets(reversed(targets))
                            self.assertEqual(sub is plan, needed == set(names))
                            self.assertEqual(sub is plan, set(plan.sinks).issubset(targets))
                            sparse = padded.for_targets(targets)
                            self.assertEqual(sparse, sub)
                            self.assertEqual(sparse.rank, sub.rank)
                            self.assertEqual(tuple(sub.nodes), tuple(v for v in insertion if v in needed))
                            self.assertEqual(sub.order, tuple(v for v in plan.order if v in needed))


if __name__ == "__main__":
    unittest.main()
