"""Run the entire local test suite. No external services or timing thresholds."""
from __future__ import annotations

import sys
import threading
import unittest
from pathlib import Path

if __package__:
    from .dispatch import Job, Operation, Ref, Scope, dispatch
    from . import mockbench
else:
    from dispatch import Job, Operation, Ref, Scope, dispatch
    import mockbench


class DispatcherTests(unittest.TestCase):
    def test_published_example_and_benchmarks(self):
        import asyncio
        if __package__:
            from . import bench
            from .mockbench import async_bench, example
        else:
            import bench
            from mockbench import async_bench, example
        result = example.run()
        self.assertEqual(tuple(r.value for r in result.results), example.EXPECTED_VALUES)
        self.assertEqual((result.executed, result.reused, result.skipped), (5, 1, 0))
        setup = bench.setup(repeat=2, workers=2, cases=("hot",))
        self.assertEqual(setup["cases"]["hot"]["logical"], 80)
        self.assertEqual(len(setup["cases"]["hot"]["samples_ms"]), 2)
        thread_report = bench.run(repeat=1, workers=2, scale=0, cases=("mixed", "repeated"))
        async_report = asyncio.run(async_bench.run(repeat=1, workers=2, scale=0,
                                                  cases=("mixed", "repeated")))
        for report in (thread_report, async_report):
            self.assertEqual(report["cases"]["repeated"]["logical"], 20)
            self.assertEqual(report["cases"]["repeated"]["unique"], 4)
            self.assertEqual(report["cases"]["mixed"]["unique"], 9)
            self.assertIn("priority", report["cases"]["mixed"]["ms"])

    def test_empty(self):
        b = dispatch([], {})
        self.assertEqual((b.results, b.executed, b.reused, b.skipped), ((), 0, 0, 0))

    def test_validate_entire_batch_first(self):
        log = []
        registry = {"mark": Operation(lambda a: log.append(1)),
                    "p": Operation(lambda a: a, pure=True)}
        cycle = []
        cycle.append(cycle)
        bad = (
            [Job("first", "p")],
            [Job("b", "missing")],
            [Job("b", "p", {"v": float("inf")})],
            [Job("b", "p", {"v": cycle})],
            [Job("b", "p", cost=True)],
            [Job("b", "p", depends_on=("none",))],
            [Job("b", "p", depends_on=("first", "first"))],
            [Job("b", "p", depends_on=("b",))],
            [Job("b", "p", {"x": 1}, bindings={"x": Ref("first")})],
            [Job("b", "p", bindings={"x": Ref("first", (-1,))})],
            [Job("b", "p", bindings={"x": Ref("first", (True,))})],
            [Job("b", "p", bindings={"x": Ref("c")}), Job("c", "p", depends_on=("b",))],
            [Job("b", "p", depends_on=("c",)), Job("barrier", "mark"), Job("c", "p")],
        )
        for rest in bad:
            with self.assertRaises(ValueError):
                dispatch([Job("first", "mark"), *rest], registry)
        for option in (dict(workers=0), dict(workers=True), dict(scope=Scope(scope="")),
                       dict(prioritize=1), dict(deduplicate=0)):
            with self.assertRaises(ValueError):
                dispatch([Job("first", "mark")], registry, **option)
        self.assertEqual(log, [])

    def test_ready_jobs_do_not_wait_for_unrelated_work(self):
        # Dispatching waves instead of releasing individual children would
        # deadlock here. The timeout bounds a failing test without imposing
        # any normal performance requirement.
        finished = threading.Event()

        def slow(_):
            return finished.wait(3)

        def child(a):
            finished.set()
            return a["value"] + 3

        jobs = [
            Job("out", "child", bindings={"value": Ref("fast", ("items", 1))}),
            Job("slow", "slow"),
            Job("fast", "fast"),
        ]
        registry = {"fast": Operation(lambda a: {"items": [3, 9]}, pure=True),
                    "slow": Operation(slow, pure=True),
                    "child": Operation(child, pure=True)}
        b = dispatch(jobs, registry, workers=2)
        self.assertEqual([r.id for r in b.results], ["out", "slow", "fast"])
        self.assertIs(b.results[1].value, True)
        self.assertEqual(b.results[0].value, 12)

    def test_in_flight_reuse_and_serial_barrier(self):
        sync = threading.Barrier(2)
        counts = []
        coordinator = threading.get_ident()

        def read(a):
            counts.append(a["x"])
            sync.wait(3)
            return a["x"]

        def barrier(_):
            return len(counts) == 2 and threading.get_ident() == coordinator

        registry = {"read": Operation(read, pure=True), "barrier": Operation(barrier)}
        jobs = [Job(str(i), "read", {"x": v}) for i, v in enumerate((1, 1, 2))]
        jobs += [Job("barrier", "barrier"), Job("more", "read", {"x": 1}),
                 Job("last", "read", {"x": 2})]
        b = dispatch(jobs, registry, workers=2)
        self.assertEqual((b.executed, b.reused, b.skipped), (5, 1, 0))
        self.assertEqual([r.value for r in b.results], [1, 1, 2, True, 1, 2])
        self.assertIs(b.results[3].value, True)
        self.assertEqual(sorted(counts), [1, 1, 2, 2])

    def test_duplicate_waits_for_its_own_dependencies(self):
        def fail(a):
            raise RuntimeError("not exposed in results")

        registry = {"f": Operation(lambda a: 1, pure=True),
                    "fail": Operation(fail, pure=True)}
        jobs = [Job("before", "f"), Job("bad", "fail"),
                Job("duplicate", "f", depends_on=("bad",)), Job("independent", "f")]
        for workers in (1, 3):
            b = dispatch(jobs, registry, workers=workers)
            self.assertEqual([r.error for r in b.results],
                             [None, "operation_failed", "dependency_failed", None])
            self.assertEqual((b.executed, b.reused, b.skipped), (2, 1, 1))

    def test_failed_region_cannot_reach_writes(self):
        writes = []
        registry = {"read": Operation(lambda a: None, pure=True),
                    "write": Operation(lambda a: writes.append(a))}
        jobs = [Job("a", "read"), Job("b", "read", bindings={"x": Ref("a", ("x",))}),
                Job("c", "write"), Job("d", "read"), Job("e", "write")]
        b = dispatch(jobs, registry)
        self.assertEqual([r.error for r in b.results],
                         [None, "invalid_binding", "aborted", "aborted", "aborted"])
        self.assertEqual(writes, [])
        self.assertEqual((b.executed, b.reused, b.skipped), (1, 0, 4))

    def test_failing_write_blocks_later_work(self):
        registry = {"bad": Operation(lambda a: 1/0), "later": Operation(lambda a: 1, pure=True)}
        b = dispatch([Job("x", "bad"), Job("y", "later")], registry)
        self.assertEqual([r.error for r in b.results], ["operation_failed", "aborted"])

    def test_ready_queue_prioritizes_long_paths(self):
        log = []

        def record(a):
            log.append(a["n"])
            return a["n"]

        jobs = [Job("a", "record", {"n": 0}, cost=3), Job("b", "record", {"n": 1}),
                Job("c", "record", {"n": 2}, depends_on=("b",), cost=5)]
        result = dispatch(jobs, {"record": Operation(record, pure=True)},
                          workers=1, prioritize=True)
        self.assertEqual(log, [1, 2, 0])
        self.assertEqual([r.value for r in result.results], [0, 1, 2])

    def test_differential_mock_batches(self):
        for jobs in mockbench.workloads().values():
            want = [r.value for r in mockbench.expected(jobs)]
            for workers in (1, 4):
                for reuse in (False, True):
                    for prioritize in (False, True):
                        runner = mockbench.MockTools(scale=0)
                        registry = {
                            name: Operation(lambda a, op=name: runner.call(
                                mockbench.Request(op, a["key"])).value, pure=True)
                            for name in {j.tool for j in jobs}
                        }
                        items = [Job(str(i), j.tool, {"key": j.key}, cost=mockbench.latency_ms(j))
                                 for i, j in enumerate(jobs)]
                        b = dispatch(items, registry, workers=workers,
                                     deduplicate=reuse, prioritize=prioritize)
                        self.assertEqual([r.value for r in b.results], want)
                        self.assertEqual(b.executed, len(set(jobs)) if reuse else len(jobs))
                        self.assertEqual(b.executed, runner.stats().calls)
                        self.assertLessEqual(runner.stats().peak_active, workers)
                        self.assertEqual(b.executed+b.reused, len(jobs))


def main():
    directory = Path(__file__).resolve().parent
    loader = unittest.defaultTestLoader
    suite = loader.loadTestsFromTestCase(DispatcherTests)
    top = directory.parent if __package__ else directory
    suite.addTests(loader.discover(str(directory), pattern="test_*.py", top_level_dir=str(top)))
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
