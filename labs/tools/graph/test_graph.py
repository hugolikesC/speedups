"""Run from labs/tools with python3 -B -m unittest graph.test_graph."""
import unittest
from itertools import permutations

from . import PlanError, plan


def pure(name, *deps, **extra):
    return dict(id=name, pure=True, depends_on=deps, **extra)


class Planning(unittest.TestCase):
    def test_empty_and_forward_reference(self):
        self.assertEqual(plan([]).ready([]), ())
        p = plan((pure("end", "last"), pure("other"), pure("last")))
        self.assertEqual(p.ids, ("end", "other", "last"))
        self.assertEqual(p.ready(()), (1, 2))
        self.assertEqual(p.ready([2], [1]), (0,))
        self.assertEqual(p.ready([2, 0]), (1,))

    def test_barriers_and_failure_edges(self):
        p = plan([pure("a"), pure("b"), {"id": "c"}, pure("d", "c"),
                  pure("e"), pure("f", exclusive=True), {"id": "g", "exclusive": False}])
        self.assertEqual(p.exclusive, (False, False, True, False, False, True, True))
        self.assertEqual(p.epochs, (0, 0, 0, 1, 1, 1, 2))
        self.assertEqual(p.parents, ((), (), (0, 1), (2,), (2,), (3, 4), (5,)))
        self.assertEqual(p.explicit, ((), (), (), (2,), (), (), ()))
        self.assertEqual(p.ready([0], [1]), ())
        self.assertEqual(p.ready([0, 1]), (2,))
        self.assertEqual(p.ready(range(3)), (3, 4))
        self.assertEqual(p.ready(range(3), [3]), (4,))
        self.assertEqual(p.ready(range(5)), (5,))
        self.assertEqual(p.ready(range(6)), (6,))

    def test_malformed_and_cyclic(self):
        for calls in (
            None, "bad", {}, [3], [{}], [{"id": ""}], [{"id": " "}], [{"id": 1}],
            [pure("a"), pure("a")], [{"id": "a", "pure": 1}],
            [{"id": "a", "exclusive": None}], [{"id": "a", "depends_on": "a"}],
            [pure("a", False)], [pure("a", "a")], [pure("a", "absent")],
            [pure("a"), pure("b", "a", "a")],
            [pure("free"), pure("a", "b"), pure("b", "a")],
            [pure("a", "c"), {"id": "b"}, pure("c")],
        ):
            with self.subTest(calls=calls), self.assertRaises(PlanError):
                plan(calls)

    def test_bad_frontier(self):
        p = plan([pure("a"), {"id": "b"}, pure("c")])
        for done, busy in (([0], [0]), ([2], []), ([], [2]), ([-1], []), ([], [True])):
            with self.assertRaises(PlanError):
                p.ready(done, busy)

    def test_incremental(self):
        graph = plan([pure("a", "b"), pure("b"), pure("c"),
                      {"id": "barrier"}, pure("d"), pure("e")])
        q = graph.frontier()
        self.assertFalse(q.done)
        self.assertTrue(plan([]).frontier().done)
        self.assertEqual(q.take(0), ())
        self.assertEqual(q.take(1), (1,))
        self.assertEqual((q.running, q.available), (1, 1))
        q.finish(1)
        self.assertEqual(q.take(2), (0, 2))
        q.finish(2)
        self.assertEqual(q.take(), ())
        q.finish(0)
        self.assertEqual(q.take(), (3,))
        q.finish(3)
        self.assertEqual(q.take(), (4, 5))
        q.finish(4)
        q.finish(5)
        self.assertTrue(q.done)
        self.assertEqual((q.running, q.available), (0, 0))
        self.assertEqual(graph.frontier().take(), (1, 2))

    def test_longest_first(self):
        p = plan([pure("a"), pure("b", "c"), pure("c"), pure("d", "c"),
                  {"id": "barrier"}, pure("e"), pure("f")])
        costs = (7, 6, 2, 6, 1, 4, 5)
        self.assertEqual(p.longest_paths(costs), (13, 12, 14, 12, 6, 4, 5))
        q = p.frontier(costs)
        self.assertEqual(q.take(1), (2,))
        q.finish(2)
        self.assertEqual(q.take(), (0, 1, 3))
        for i in (3, 0, 1):
            q.finish(i)
        self.assertEqual(q.take(), (4,))
        q.finish(4)
        self.assertEqual(q.take(), (6, 5))
        self.assertEqual(p.frontier().take(), (0, 2))
        self.assertTrue(plan([]).frontier(()).done)

    def test_two_worker_schedule(self):
        # Discrete events with known durations. No sleep or concurrent work.
        p = plan([pure("x"), pure("y"), pure("a"), pure("b", "a"), pure("c", "b")])
        times = (3, 3, 2, 2, 2)

        def simulate(q):
            now, ends = 0, {}
            while not q.done:
                for i in q.take(2 - q.running):
                    ends[i] = now + times[i]
                now = min(ends.values())
                for i in tuple(ends):
                    if ends[i] == now:
                        del ends[i]
                        q.finish(i)
            return now

        self.assertEqual(simulate(p.frontier()), 9)
        self.assertEqual(simulate(p.frontier(times)), 6)

    def test_invalid_costs(self):
        p = plan([pure("a")])
        for costs in ((), (1, 2), [1], (False,), (True,), (0,), (-1,), (2.0,), ("1",)):
            with self.subTest(costs=costs), self.assertRaises(PlanError):
                p.frontier(costs)

    def test_invalid_transitions(self):
        q = plan([pure("a")]).frontier()
        for bad in (False, -1, 0.0):
            with self.assertRaises(PlanError):
                q.take(bad)
        with self.assertRaises(PlanError):
            q.finish(0)
        self.assertEqual(q.take(), (0,))
        for bad in (-1, 1, False):
            with self.assertRaises(PlanError):
                q.finish(bad)
        q.finish(0)
        with self.assertRaises(PlanError):
            q.finish(0)

    def test_linear_barrier_count(self):
        n = 1500
        p = plan([{"id": str(i)} for i in range(n)])
        self.assertEqual(sum(map(len, p.parents)), n - 1)
        self.assertEqual(p.ready(()), (0,))

    def test_every_three_job_graph(self):
        # A dense specification uses every ordering pair involving a barrier.
        # Enumerate serial schedules independently of the planner's algorithm.
        jobs = range(3)
        pairs = tuple(permutations(jobs, 2))
        for mask in range(8):
            bars = {i for i in jobs if mask >> i & 1}
            order = {(i, j) for i, j in pairs if i < j and {i, j} & bars}
            for bits in range(64):
                deps = {pair for k, pair in enumerate(pairs) if bits >> k & 1}
                calls = [pure(str(i), *(str(j) for j in jobs if (j, i) in deps),
                              exclusive=i in bars) for i in jobs]
                schedules = [s for s in permutations(jobs)
                             if all(s.index(i) < s.index(j) for i, j in deps | order)]
                if not schedules:
                    with self.assertRaises(PlanError):
                        plan(calls)
                    continue
                p = plan(calls)
                # Score every simple path in the dense specification.
                costs = (2, 3, 5)
                scores = list(costs)
                for length in (2, 3):
                    for path in permutations(jobs, length):
                        if set(zip(path, path[1:])) <= (order | deps):
                            start = path[0]
                            scores[start] = max(scores[start], sum(costs[i] for i in path))
                self.assertEqual(p.longest_paths(costs), tuple(scores))
                for s in schedules:
                    q = p.frontier()
                    weighted = p.frontier(costs)
                    running = set()
                    for k in jobs:
                        done = set(s[:k])
                        expected = {x[k] for x in schedules if set(x[:k]) == done}
                        self.assertEqual(p.ready(done), tuple(sorted(expected)))
                        self.assertEqual(q.take(), tuple(sorted(expected - running)))
                        ranked = sorted(expected - running, key=lambda i: (-scores[i], i))
                        self.assertEqual(weighted.take(), tuple(ranked))
                        running = expected - {s[k]}
                        q.finish(s[k])
                        weighted.finish(s[k])
                    self.assertTrue(q.done and weighted.done)


if __name__ == "__main__":
    unittest.main()
