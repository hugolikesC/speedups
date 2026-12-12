"""Workload and benchmark checks with no assertions about timing wins."""
import asyncio
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import math
import unittest

if __package__:
    from .bench import METHODS, benchmark, main as bench_main, trial
    from .fixtures import Worker, fixtures, payload
    from .planning import build_plan
else:
    from bench import METHODS, benchmark, main as bench_main, trial
    from fixtures import Worker, fixtures, payload
    from planning import build_plan


class FixturesTest(unittest.TestCase):
    def test_topologies_and_service_costs(self):
        # Tasks, edges, levels, total ticks, critical ticks, estimated critical.
        fan = (19, 30, 7, 58, 22, 22)
        expected = {
            "straggler": (7, 7, 6, 36, 20, 20),
            "chain_last": fan,
            "chain_first": fan,
            "all_to_all": (10, 24, 4, 22, 7, 7),
            "bad_estimates": (19, 30, 7, 58, 22, 10),
            "pipeline": (19, 26, 11, 118, 22, 22),
            "zero_delay": (19, 30, 7, 0, 0, 0),
        }
        seen = {}
        for case in fixtures(unit_ms=1000):
            plan = build_plan(case.nodes)
            self.assertEqual(tuple(case.oracle()), tuple(plan.nodes))
            self.assertEqual(set(plan.nodes), set(case.service))
            self.assertEqual([k for k, v in plan.children.items() if not v], ["sink"])
            seen[case.name] = (
                len(case.nodes), sum(len(n.deps) for n in case.nodes), len(plan.levels),
                sum(case.service.values()), case.path_time(), plan.critical_duration)
        self.assertEqual(seen, expected)

    def test_pipeline_releases_and_barriers(self):
        case = next(c for c in fixtures(1000) if c.name == "pipeline")
        plan = build_plan(case.nodes)
        for i in range(9):
            stage = f"stage{i}"
            side = f"side{i}"
            self.assertEqual(plan.nodes[stage].deps, (f"stage{i-1}",) if i else ())
            self.assertEqual(plan.nodes[side].deps, (stage,))
            self.assertEqual((case.service[stage], case.service[side]), (1, 12))
        self.assertEqual(plan.nodes["sink"].deps, tuple(f"side{i}" for i in range(9)))
        # At least two workers suffice within each layer. Waiting for every
        # layer costs nine slow branches plus the first and last short tasks.
        self.assertEqual(max(map(len, plan.levels)), 2)
        self.assertEqual(sum(max(case.service[n] for n in level)
                             for level in plan.levels), 110)

    def test_predictions_do_not_modify_work(self):
        graphs = {c.name: c for c in fixtures()}
        true = graphs["chain_first"]
        bad = graphs["bad_estimates"]
        self.assertEqual(true.service, bad.service)
        self.assertEqual(true.oracle(), bad.oracle())
        self.assertNotEqual(true.nodes, bad.nodes)
        self.assertEqual(graphs["zero_delay"].oracle(), graphs["chain_last"].oracle())
        self.assertEqual(sorted(true.service.values()),
                         sorted(graphs["chain_last"].service.values()))

    def test_order_independent_inputs(self):
        first = payload("x", {"u": "1", "v": "2"})
        self.assertEqual(first, payload("x", {"v": "2", "u": "1"}))
        self.assertNotEqual(first, payload("x", {"u": "1", "v": "3"}))
        self.assertNotEqual(first, payload("y", {"u": "1", "v": "2"}))

    def test_cli_one_case_json(self):
        for name, work in (("pipeline", 118), ("zero_delay", 0)):
            output = StringIO()
            with redirect_stdout(output):
                bench_main(["--case", name, "--quick", "--unit-ms", "0.01", "--json"])
            data = json.loads(output.getvalue())
            self.assertEqual([r["fixture"] for r in data["cases"]], [name])
            row = data["cases"][0]
            self.assertAlmostEqual(row["work_ms"], work * 0.01)
            offset = [c.name for c in fixtures()].index(name) % len(METHODS)
            self.assertEqual(tuple(s["method"] for s in row["samples"]),
                             METHODS[offset:] + METHODS[:offset])

    def test_cli_unknown_case(self):
        errors = StringIO()
        with redirect_stderr(errors), self.assertRaises(SystemExit) as error:
            bench_main(["--case", "missing"])
        self.assertEqual(error.exception.code, 2)
        self.assertIn("missing", errors.getvalue())

    def test_invalid_scale(self):
        for unit in (0, -1, math.inf, math.nan):
            with self.subTest(unit=unit), self.assertRaises(ValueError):
                fixtures(unit)


class BenchmarkTest(unittest.IsolatedAsyncioTestCase):
    async def test_instrumentation_rejects_wrong_inputs(self):
        graph = fixtures()[-1]
        worker = Worker(graph, 1)
        with self.assertRaisesRegex(RuntimeError, "premature"):
            await worker.call("leaf00", {"root": graph.oracle()["root"]})
        root = await worker.call("root", {})
        with self.assertRaisesRegex(RuntimeError, "duplicate"):
            await worker.call("root", {})
        with self.assertRaisesRegex(RuntimeError, "incorrect"):
            await worker.call("leaf00", {"root": "wrong"})
        with self.assertRaisesRegex(RuntimeError, "incorrect"):
            await worker.call("leaf00", {})
        self.assertEqual(await worker.call("leaf00", {"root": root}),
                         graph.oracle()["leaf00"])

    async def test_instrumentation_enforces_limit(self):
        case = fixtures()[-1]
        worker = Worker(case, 1)
        root = await worker.call("root", {})
        inputs = {"root": root}
        first = asyncio.create_task(worker.call("leaf00", inputs))
        await asyncio.sleep(0)
        try:
            with self.assertRaisesRegex(RuntimeError, "concurrent"):
                await worker.call("leaf01", inputs)
        finally:
            await first
        self.assertEqual(worker.active, 0)

    async def test_trials_check_complete_ordered_output(self):
        case = fixtures()[-1]
        expected = case.oracle()
        for method in METHODS:
            stats = await trial(case, expected, 1, method)
            self.assertEqual(stats["worker_peak"], 1)
        reversed_output = dict(reversed(list(expected.items())))
        for method in ("direct", "critical"):
            with self.assertRaises(RuntimeError):
                await trial(case, reversed_output, 4, method)

    async def test_all_workloads(self):
        data = await benchmark(limit=2, repeats=1, unit_ms=0.01)
        json.dumps(data, allow_nan=False)
        self.assertEqual(len(data["cases"]), len(fixtures()))
        for i, row in enumerate(data["cases"]):
            self.assertEqual(row["ideal_lower_bound_ms"],
                             max(row["work_ms"]/2, row["path_ms"]))
            offset = i % len(METHODS)
            self.assertEqual(tuple(s["method"] for s in row["samples"]),
                             METHODS[offset:] + METHODS[:offset])
            for sample in row["samples"]:
                self.assertLessEqual(sample["worker_peak"], 2)
                self.assertAlmostEqual(sample["wall_ms"],
                                       sample["setup_ms"] + sample["execution_and_results_ms"])
                self.assertEqual(row["median_wall_ms"][sample["method"]], sample["wall_ms"])

    async def test_invalid_settings(self):
        with self.assertRaisesRegex(ValueError, "unknown fixture"):
            await benchmark(limit=1, repeats=1, unit_ms=0.1, case_name="missing")
        for limit, repeats in ((0, 1), (4, 0)):
            with self.assertRaises(ValueError):
                await benchmark(limit=limit, repeats=repeats, unit_ms=0.1)


if __name__ == "__main__":
    unittest.main()
