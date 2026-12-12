"""Differential tests of parallel coroutines using only in-memory functions."""
import asyncio
import unittest

from .test_dispatch_dag import evaluate, make_jobs, serial

if "." in (__package__ or ""):
    from ..dispatch import Job, Operation, Ref, dispatch, dispatch_async
else:
    from dispatch import Job, Operation, Ref, dispatch, dispatch_async


def operations(handler):
    return {
        "read": Operation(handler("read"), pure=True, order_insensitive=True),
        "fresh": Operation(handler("fresh"), pure=True, reuse=False),
        "write": Operation(handler("write")),
        "fence": Operation(handler("fence"), pure=True, exclusive=True),
    }


class AsyncDAG(unittest.IsolatedAsyncioTestCase):
    async def test_generated(self):
        observed_overlap = False
        for seed in range(12):
            jobs = make_jobs(seed)
            reuse = bool(seed & 1)
            workers = (1, 2, 4)[seed % 3]
            options = dict(workers=workers, deduplicate=reuse, prioritize=bool(seed & 2))
            with self.subTest(seed=seed, **options):
                expected, writes, hits = serial(jobs, reuse)
                baseline = [11]
                sync = operations(lambda name: lambda args: evaluate(baseline, name, args))
                legacy = dispatch(jobs, sync, **options)
                store, active, overlaps, entries = [11], [], [], []

                def handler(name):
                    async def run(args):
                        exclusive = name in ("fence", "write")
                        if active and (exclusive or any(active)):
                            overlaps.append(name)
                        active.append(exclusive)
                        entries.append(len(active))
                        try:
                            await asyncio.sleep(0)
                            value = evaluate(store, name, args)
                            await asyncio.sleep(0)
                            return value
                        finally:
                            active.remove(exclusive)
                    return run

                result = await dispatch_async(jobs, operations(handler), **options)
                self.assertEqual(active, [])
                self.assertEqual(overlaps, [])
                self.assertLessEqual(max(entries), workers)
                observed_overlap |= max(entries) > 1
                self.assertEqual(len(entries), len(jobs) - hits)
                self.assertEqual(store, writes)
                self.assertEqual(baseline, writes)
                self.assertEqual([(r.id, r.value) for r in result.results], expected)
                self.assertEqual(result, legacy)
                out = {r.id: r.value for r in result.results}
                out["0-root"]["data"][0]["answer"] = None
                self.assertEqual(out["0-twin"]["data"][0]["answer"], 13)
        self.assertTrue(observed_overlap)

    async def test_failure_propagation(self):
        jobs = [
            Job("bound", "read", bindings={"x": Ref("bad")}),
            Job("bad", "fail"),
            Job("copy", "fail"),
            Job("dependent", "read", depends_on=("copy",)),
            Job("peer", "read"),
            Job("path", "read", bindings={"x": Ref("peer", ("missing",))}),
            Job("chain", "read", depends_on=("path",)),
            Job("barrier", "write"),
            Job("later", "read"),
        ]
        calls = []

        def fail(args):
            raise ValueError("deliberate failure")

        def wrap(name, function):
            async def run(args):
                calls.append(name)
                await asyncio.sleep(0)
                return function(args)
            return run

        funcs = {"fail": fail, "read": lambda args: {"ok": 1}, "write": lambda args: 0}
        sync = {name: Operation(fn, pure=name != "write") for name, fn in funcs.items()}
        coroutines = {name: Operation(wrap(name, fn), pure=name != "write")
                      for name, fn in funcs.items()}
        legacy = dispatch(jobs, sync, workers=2, prioritize=True)
        result = await dispatch_async(jobs, coroutines, workers=2, prioritize=True)
        self.assertEqual(result, legacy)
        self.assertCountEqual(calls, ["fail", "read"])
        self.assertEqual((result.executed, result.reused, result.skipped), (2, 1, 6))
        self.assertEqual([r.error for r in result.results], [
            "dependency_failed", "operation_failed", "operation_failed", "dependency_failed",
            None, "invalid_binding", "dependency_failed", "aborted", "aborted",
        ])


if __name__ == "__main__":
    unittest.main()
