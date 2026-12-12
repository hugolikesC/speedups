"""Cross-check 64 forward-edge graphs × 4 scenarios × 5 policies = 1,280 runs.

Every subset of the six possible edges in the fixed order a,b,c,d appears.
A fixed seed varies declaration order, dependency order, estimates and yields.
The reference computes target ancestors and outcomes by recursive evaluation.
Exactly 640 runs drop intermediates. Ten additional single-slot runs compare
target results with and without cancellation of an unneeded branch.
"""
import asyncio
from itertools import combinations
import random
import unittest

if __package__:
    from .execution import run
    from .planning import Node, build_plan
else:
    from execution import run
    from planning import Node, build_plan


POLICIES = ("serial", "levels", "fifo", "critical", "depth")


class PlannedFailure(Exception):
    pass


def reference(parents, targets, failures):
    states = {}
    values = {}

    def evaluate(name):
        if name in states:
            return
        for dep in parents[name]:
            evaluate(dep)  # Include even siblings of an unsuccessful prerequisite.
        if any(d not in values for d in parents[name]):
            states[name] = "blocked"
        elif name in failures:
            states[name] = "failed"
        else:
            states[name] = "succeeded"
            values[name] = (name, tuple(values[d] for d in parents[name]))

    for target in parents if targets is None else targets:
        evaluate(target)
    return states, values


class DifferentialTests(unittest.TestCase):
    def test_small_graphs(self):
        self.assertEqual(asyncio.run(self.exercise()), (1280, 640))

    async def exercise(self):
        rng = random.Random(73021)
        scenarios = (
            (None, ()),
            (None, ("a", "c")),
            (("d", "b", "d"), ()),
            (("d",), ("b",)),
        )
        count = compact = 0
        for mask in range(64):
            parents = {name: [] for name in "abcd"}
            for bit, (a, b) in enumerate(combinations("abcd", 2)):
                if mask & (1 << bit):
                    parents[b].append(a)
            for deps in parents.values():
                rng.shuffle(deps)

            used = {dep for deps in parents.values() for dep in deps}

            for i, (targets, failures) in enumerate(scenarios):
                names = rng.sample("abcd", 4)
                plan = build_plan(Node(n, tuple(parents[n]), rng.randrange(5)) for n in names)
                yields = {n: rng.randrange(4) for n in names}
                limit = 1 + (mask + i) % 4
                states, values = reference(parents, targets, failures)
                selected = [n for n in names if n in states]
                launched = [n for n in selected if states[n] != "blocked"]
                failed = [n for n in selected if states[n] == "failed"]
                sinks = [n for n in selected if n not in used]
                for j, policy in enumerate(POLICIES):
                    keep = (mask.bit_count() + i + j) % 2 == 0
                    requested = targets if targets is not None else sinks
                    result_order = selected if keep else requested
                    retained = {n: values[n] for n in selected if n in values and n in result_order}
                    with self.subTest(mask=mask, scenario=i, policy=policy, keep=keep):
                        starts = []
                        inputs_seen = {}
                        finished = set()
                        active = peak = 0

                        async def worker(name, inputs):
                            nonlocal active, peak
                            starts.append(name)
                            inputs_seen[name] = dict(inputs)
                            if not set(parents[name]) <= finished:
                                raise RuntimeError("premature task start")
                            active += 1
                            peak = max(peak, active)
                            try:
                                for _ in range(yields[name]):
                                    await asyncio.sleep(0)
                                if name in failures:
                                    raise PlannedFailure(name)
                                return name, tuple(inputs[d] for d in parents[name])
                            finally:
                                active -= 1
                                finished.add(name)

                        report = await run(plan, worker, limit=limit, policy=policy,
                                           targets=targets, keep_intermediates=keep)
                        self.assertEqual(active, 0)
                        self.assertLessEqual(peak, 1 if policy == "serial" else limit)
                        self.assertCountEqual(starts, launched)
                        self.assertCountEqual(report.order, launched)
                        self.assertEqual(inputs_seen, {
                            n: {d: values[d] for d in parents[n]} for n in launched
                        })
                        self.assertEqual(list(report.states), selected)
                        self.assertEqual(report.states, states)
                        self.assertEqual(list(report.values), list(retained))
                        self.assertEqual(report.values, retained)
                        self.assertEqual(report.result_names, tuple(result_order))
                        for omitted in values.keys() - retained.keys():
                            with self.assertRaises(KeyError):
                                report.results((omitted,))
                        self.assertEqual(list(report.errors), failed)
                        for n in failed:
                            self.assertIsInstance(report.errors[n], PlannedFailure)
                            self.assertEqual(report.errors[n].args, (n,))
                        self.assertEqual(report.ok, not failed)
                        keys = list(reversed(retained)) + list(retained)[:1]
                        self.assertEqual(report.results(keys), tuple(values[n] for n in keys))
                        if any(n not in values for n in result_order):
                            with self.assertRaises(KeyError):
                                report.results()
                        else:
                            self.assertEqual(report.results(), tuple(values[n] for n in result_order))
                            if targets:
                                self.assertEqual(report.results(targets),
                                                 tuple(values[n] for n in targets))
                        count += 1
                        compact += int(not keep)
        return count, compact

    def test_cancel_only_unused_ancestors(self):
        asyncio.run(self.compare_pruning())

    async def compare_pruning(self):
        # One slot and the highest rank for "fail" make pruning deterministic.
        parents = {"fail": (), "shared": (), "extra": (),
                   "detour": ("shared", "extra"), "join": ("fail", "detour"),
                   "keep": ("shared",)}
        plan = build_plan(Node(n, deps, 20 if n == "fail" else 1)
                          for n, deps in parents.items())
        targets = ("keep", "join", "keep")
        states, values = reference(parents, targets, {"fail"})

        async def worker(name, inputs):
            await asyncio.sleep(0)
            if name == "fail":
                raise PlannedFailure(name)
            return name, tuple(inputs[d] for d in parents[name])

        for policy in POLICIES:
            for cancel in (False, True):
                with self.subTest(policy=policy, cancel_unused=cancel):
                    report = await run(plan, worker, policy=policy, limit=1, targets=targets,
                                       keep_intermediates=False, cancel_unused=cancel)
                    expected = dict(states)
                    if cancel:
                        expected.update(extra="cancelled", detour="cancelled")
                    self.assertEqual(report.states, expected)
                    self.assertEqual(list(report.errors), ["fail"])
                    self.assertEqual(report.values, {"keep": values["keep"]})
                    self.assertEqual(report.results(("keep", "keep")), (values["keep"],)*2)
                    with self.assertRaises(KeyError):
                        report.results()


if __name__ == "__main__":
    unittest.main()
