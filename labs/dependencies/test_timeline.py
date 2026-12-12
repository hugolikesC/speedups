"""Deterministic checks for schedule witnesses and exact integer lower bounds."""

import unittest

if __package__:
    from .fixtures import fixtures
    from .planning import Node, build_plan
    from .timeline import POLICIES, schedule
else:
    from fixtures import fixtures
    from planning import Node, build_plan
    from timeline import POLICIES, schedule


class TimelineTests(unittest.TestCase):
    def verify(self, plan, ticks, limit, policy, result):
        """Check each interval as a certificate independently of dispatch choices."""
        starts = [a for a, _, _ in result.spans]
        self.assertEqual(starts, sorted(starts))
        self.assertEqual(len(result.spans), len(plan.nodes))
        ends = {}
        for start, end, name in result.spans:
            self.assertGreaterEqual(start, 0)
            self.assertNotIn(name, ends)
            self.assertEqual(end - start, ticks[name])
            for dep in plan.nodes[name].deps:
                self.assertLessEqual(ends[dep], start)
            ends[name] = end
        self.assertEqual(set(ends), set(plan.nodes))
        self.assertEqual(result.makespan, max(ends.values(), default=0))
        self.assertEqual(result.work, sum(ticks.values()))
        self.assertLessEqual(result.lower_bound, result.makespan)
        if policy in ("fifo", "critical"):
            self.assertLessEqual(
                limit * result.makespan, result.work + (limit - 1) * result.chain
            )
        cap = 1 if policy == "serial" else limit
        for t in set(starts):
            self.assertLessEqual(sum(a <= t < b for a, b, _ in result.spans), cap)
        if policy == "serial":
            self.assertEqual(tuple(ends), plan.order)
            self.assertEqual(result.makespan, result.work)
        if policy == "levels":
            for previous, group in zip(plan.levels, plan.levels[1:]):
                self.assertLessEqual(max(ends[n] for n in previous),
                                     min(ends[n] - ticks[n] for n in group))

    def test_all_fixtures_and_several_worker_limits(self):
        # Four workers, with columns chain, serial, levels, fifo, critical.
        expected = {
            "straggler": (20, 36, 32, 20, 20),
            "chain_last": (22, 58, 30, 31, 22),
            "chain_first": (22, 58, 30, 27, 22),
            "all_to_all": (7, 22, 7, 7, 7),
            "bad_estimates": (22, 58, 31, 27, 31),
            "pipeline": (22, 118, 110, 40, 38),
            "zero_delay": (0, 0, 0, 0, 0),
        }
        self.assertEqual(POLICIES, ("serial", "levels", "fifo", "critical"))
        for case in fixtures(unit_ms=1000):
            plan = build_plan(case.nodes)
            ticks = {n: int(t) for n, t in case.service.items()}
            self.assertEqual(ticks, case.service)
            for limit in (1, 2, 3, 4, 64):
                measured = []
                for policy in POLICIES:
                    result = schedule(plan, ticks, limit, policy)
                    self.verify(plan, ticks, limit, policy, result)
                    self.assertEqual(result.chain, case.path_time())
                    if limit == 1:
                        self.assertEqual(result.makespan, result.work)
                    if limit >= len(ticks) and policy in ("critical", "fifo"):
                        self.assertEqual(result.makespan, result.chain)
                    measured.append(result.makespan)
                if limit == 4:
                    self.assertEqual((result.chain, *measured), expected.pop(case.name))
        self.assertFalse(expected)

    def test_pipeline_attains_side_job_count_bound(self):
        case = next(c for c in fixtures(unit_ms=1000) if c.name == "pipeline")
        ticks = {n: int(t) for n, t in case.service.items()}
        plan = build_plan(case.nodes)
        sides = plan.nodes["sink"].deps
        self.assertEqual(len(sides), 9)
        self.assertEqual(plan.levels[0], ("stage0",))
        self.assertEqual({ticks[n] for n in sides}, {12})
        # All side jobs lie after the sole source and before their common sink.
        minimum = ticks["stage0"] + 12 * ((len(sides) + 3) // 4) + ticks["sink"]
        result = schedule(plan, ticks, 4, "critical")
        self.assertEqual(result.makespan, minimum)
        self.assertEqual(result.lower_bound, 30)

    def test_barrier_can_exceed_ready_queue_bound(self):
        case = next(c for c in fixtures(unit_ms=1000) if c.name == "straggler")
        ticks = {n: int(t) for n, t in case.service.items()}
        result = schedule(build_plan(case.nodes), ticks, 4, "levels")
        self.assertEqual((result.work, result.chain, result.makespan), (36, 20, 32))
        self.assertGreater(4 * result.makespan, result.work + 3 * result.chain)

    def test_upper_bound_equality_with_zero_time_ties_and_bad_estimates(self):
        # Both policies put two short jobs before the longer underestimated job.
        plan = build_plan([Node("source", duration=0), Node("a", ("source",)),
                           Node("b", ("source",)), Node("long", ("source",), 0),
                           Node("sink", ("a", "b", "long"), 0)])
        ticks = {"source": 0, "a": 1, "b": 1, "long": 2, "sink": 0}
        for policy in ("fifo", "critical"):
            result = schedule(plan, ticks, 2, policy)
            self.verify(plan, ticks, 2, policy, result)
            self.assertEqual(result.makespan, 3)
            self.assertEqual(2 * result.makespan, result.work + result.chain)

    def test_refill_within_layer_without_barrier_between_batches(self):
        plan = build_plan([Node("slow", duration=8), Node("a"), Node("b"), Node("c"),
                           Node("next", ("a",))])
        ticks = {"slow": 8, "a": 1, "b": 1, "c": 1, "next": 1}
        result = schedule(plan, ticks, 2, "levels")
        self.assertEqual(result.spans, ((0, 8, "slow"), (0, 1, "a"), (1, 2, "b"),
                                        (2, 3, "c"), (8, 9, "next")))
        self.assertEqual(schedule(plan, ticks, 2, "critical").makespan, 8)

    def test_fifo_releases_and_zero_tick_admission_batches(self):
        plan = build_plan([Node("child", ("parent",)), Node("parent"), Node("waiting")])
        ticks = {"child": 1, "parent": 0, "waiting": 1}
        result = schedule(plan, ticks, 1, "fifo")
        self.assertEqual(result.spans, ((0, 0, "parent"), (0, 1, "waiting"), (1, 2, "child")))
        self.assertEqual(schedule(plan, ticks, 1, "serial").spans[1], (0, 1, "child"))

    def test_simultaneous_completions_release_one_group(self):
        plan = build_plan([Node("a"), Node("b"), Node("joined", ("a", "b")),
                           Node("first", ("b",)), Node("last", ("a",))])
        result = schedule(plan, dict.fromkeys(plan.nodes, 1), 2, "fifo")
        self.assertEqual(result.spans[2:], ((1, 2, "joined"), (1, 2, "first"), (2, 3, "last")))

    def test_accurate_priorities_are_still_a_heuristic(self):
        ticks = dict(zip("abcde", (3, 2, 2, 3, 2)))
        plan = build_plan(Node(n, duration=t) for n, t in ticks.items())
        fifo = schedule(plan, ticks, 2, "fifo")
        critical = schedule(plan, ticks, 2, "critical")
        self.assertEqual(fifo.lower_bound, 6)
        self.assertEqual(fifo.makespan, 6)
        self.assertEqual(critical.makespan, 7)

    def test_bounds_can_be_strict_and_are_integer_exact(self):
        plan = build_plan(Node(name) for name in "abc")
        ticks = dict.fromkeys(plan.nodes, 3)
        row = schedule(plan, ticks, 2)
        self.assertEqual((row.chain, row.capacity_bound, row.makespan), (3, 5, 6))
        big = 2**80 + 1
        row = schedule(plan, dict.fromkeys(plan.nodes, big), 2)
        self.assertEqual(row.lower_bound, (3*big + 1)//2)
        self.assertEqual(row.makespan, 2*big)

    def test_empty_and_invalid_inputs(self):
        self.assertEqual(schedule(build_plan([]), {}).makespan, 0)
        plan = build_plan([Node("a")])
        for bad in ({"b": 0}, {}, {"a": 1, "b": 0}, {"a": -1}, {"a": True}, {"a": 2.0}):
            with self.assertRaises(ValueError):
                schedule(plan, bad)
        for limit in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                schedule(plan, {"a": 1}, limit)
        with self.assertRaises(ValueError):
            schedule(plan, {"a": 0}, policy="unknown")


if __name__ == "__main__":
    unittest.main()
