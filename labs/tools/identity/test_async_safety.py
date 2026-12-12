"""Async scheduling checks with explicit event handshakes and local handlers."""

import asyncio
import unittest

if __package__ and "." in __package__:
    from ..dispatch import Job, Operation, PlanError, Ref, dispatch, dispatch_async
else:
    from dispatch import Job, Operation, PlanError, Ref, dispatch, dispatch_async


# Only a deadlock guard. Assertions use event state, counts and result order.
TIMEOUT = 3


async def drain(task):
    if not task.done():
        task.cancel()
    await asyncio.wait_for(asyncio.gather(task, return_exceptions=True), TIMEOUT)


class AsyncSafetyTests(unittest.IsolatedAsyncioTestCase):
    async def test_parent_cancellation_drains_workers_before_returning(self):
        full = asyncio.Event()
        running = asyncio.Event()
        cleaning = asyncio.Event()
        allow_cleanup = asyncio.Event()
        started, cancelled, finished, writes = [], [], [], []

        async def work(args):
            i = args["i"]
            started.append(i)
            if len(started) == 2:
                full.set()
            try:
                await running.wait()
            except asyncio.CancelledError:
                cancelled.append(i)
                raise
            finally:
                cleaning.set()
                await allow_cleanup.wait()
                finished.append(i)

        async def write(args):
            writes.append(args)

        registry = {"read": Operation(work, pure=True), "write": Operation(write)}
        jobs = [Job(str(i), "read", {"i": i}) for i in range(3)] + [Job("fence", "write")]
        task = asyncio.create_task(dispatch_async(jobs, registry, workers=2))
        try:
            await asyncio.wait_for(full.wait(), TIMEOUT)
            task.cancel()
            await asyncio.wait_for(cleaning.wait(), TIMEOUT)
            self.assertFalse(task.done(), "dispatch returned before handler cleanup")
            allow_cleanup.set()
            with self.assertRaises(asyncio.CancelledError):
                await asyncio.wait_for(task, TIMEOUT)
            self.assertCountEqual(started, [0, 1])
            self.assertCountEqual(cancelled, started)
            self.assertCountEqual(finished, started)
            self.assertEqual(writes, [])
        finally:
            allow_cleanup.set()
            running.set()
            await drain(task)

    async def test_child_cannot_swallow_parent_cancellation(self):
        # A serial dispatcher's cancellation must remain distinct from the
        # handler's own decision to return a fallback when cancelled.
        for workers in (1, 4):
            with self.subTest(workers=workers):
                entered = asyncio.Event()
                holding = asyncio.Event()
                suppressed = asyncio.Event()
                writes = []

                async def read(args):
                    entered.set()
                    try:
                        await holding.wait()
                    except asyncio.CancelledError:
                        suppressed.set()
                        return "fallback"

                async def write(args):
                    writes.append(args)

                registry = {"read": Operation(read, pure=True), "write": Operation(write)}
                jobs = [Job("a", "read"), Job("b", "write")]
                task = asyncio.create_task(dispatch_async(jobs, registry, workers=workers))
                try:
                    await asyncio.wait_for(entered.wait(), TIMEOUT)
                    task.cancel()
                    with self.assertRaises(asyncio.CancelledError):
                        await asyncio.wait_for(task, TIMEOUT)
                    self.assertTrue(suppressed.is_set())
                    self.assertEqual(writes, [])
                finally:
                    holding.set()
                    await drain(task)

    async def test_child_cancellation_drains_its_peer(self):
        entered, holding, cleaned = asyncio.Event(), asyncio.Event(), asyncio.Event()
        writes = []

        async def read(args):
            if args["cancel"]:
                await entered.wait()
                raise asyncio.CancelledError
            try:
                entered.set()
                await holding.wait()
            finally:
                await asyncio.sleep(0)
                cleaned.set()

        async def write(args):
            writes.append(args)

        registry = {"read": Operation(read, pure=True), "write": Operation(write)}
        jobs = [Job("a", "read", {"cancel": True}), Job("b", "read", {"cancel": False}),
                Job("c", "write")]
        with self.assertRaises(asyncio.CancelledError):
            await asyncio.wait_for(dispatch_async(jobs, registry, workers=2), TIMEOUT)
        self.assertTrue(cleaned.is_set())
        self.assertEqual(writes, [])

    async def test_duplicate_jobs_and_worker_limit(self):
        values = [0, 0, 1, 2, 3, 1, 4, 2, 4, 5]
        jobs = [Job(f"j{i}", "read", {"i": n}) for i, n in enumerate(values)]
        for workers, reuse in ((1, True), (2, True), (3, True), (2, False)):
            with self.subTest(workers=workers, deduplicate=reuse):
                full = asyncio.Event()
                release = asyncio.Event()
                starts = []
                active = peak = 0

                async def read(args):
                    nonlocal active, peak
                    starts.append(args["i"])
                    active += 1
                    peak = max(peak, active)
                    if active == workers:
                        full.set()
                    try:
                        await release.wait()
                        await asyncio.sleep(0)
                        return args["i"]
                    finally:
                        active -= 1

                registry = {"read": Operation(read, pure=True)}
                task = asyncio.create_task(dispatch_async(jobs, registry, workers=workers,
                                                          deduplicate=reuse))
                try:
                    await asyncio.wait_for(full.wait(), TIMEOUT)
                    self.assertEqual(active, workers)
                    release.set()
                    batch = await asyncio.wait_for(task, TIMEOUT)
                finally:
                    release.set()
                    await drain(task)
                expected = sorted(set(values)) if reuse else values
                self.assertCountEqual(starts, expected)
                self.assertEqual((active, peak), (0, workers))
                self.assertEqual([r.id for r in batch.results], [j.id for j in jobs])
                self.assertEqual([r.value for r in batch.results], values)
                self.assertTrue(all(r.error is None for r in batch.results))
                self.assertEqual((batch.executed, batch.reused, batch.skipped),
                                 (len(expected), len(values) - len(expected), 0))

    async def test_mixed_registration_rejected_before_start(self):
        calls = []

        async def asynchronous(args):
            calls.append("async")

        def synchronous(args):
            calls.append("sync")

        jobs = [Job("first", "valid"), Job("last", "wrong")]
        registry = {"valid": Operation(asynchronous), "wrong": Operation(synchronous)}
        with self.assertRaises(PlanError):
            await asyncio.wait_for(dispatch_async(jobs, registry), TIMEOUT)
        self.assertEqual(calls, [])

        registry = {"valid": Operation(synchronous), "wrong": Operation(asynchronous)}
        with self.assertRaises(PlanError):
            dispatch(jobs, registry, workers=1)
        self.assertEqual(calls, [])

    async def test_async_generator_is_not_a_result_handler(self):
        calls = []

        async def valid(args):
            calls.append(args)

        async def stream(args):
            yield args

        jobs = [Job("a", "valid"), Job("b", "stream")]
        registry = {"valid": Operation(valid), "stream": Operation(stream)}
        with self.assertRaises(PlanError):
            await asyncio.wait_for(dispatch_async(jobs, registry), TIMEOUT)
        self.assertEqual(calls, [])
        with self.assertRaises(PlanError):
            dispatch([Job("b", "stream")], registry)

    async def test_binding_errors_block_later_writes(self):
        calls = []

        async def seed(args):
            calls.append("seed")
            return {"rows": [{"value": 1}]}

        async def unexpected(args):
            calls.append("unexpected")

        registry = {"seed": Operation(seed, pure=True),
                    "read": Operation(unexpected, pure=True), "write": Operation(unexpected)}
        for path in (("rows", 1), ("rows", 0, "missing"), ("rows", "value")):
            with self.subTest(path=path):
                calls.clear()
                jobs = [Job("a", "seed"),
                        Job("b", "read", bindings={"item": Ref("a", path)}),
                        Job("c", "read", depends_on=("b",)),
                        Job("d", "write"), Job("e", "read")]
                batch = await asyncio.wait_for(dispatch_async(jobs, registry), TIMEOUT)
                self.assertEqual(calls, ["seed"])
                self.assertEqual([r.error for r in batch.results],
                                 [None, "invalid_binding", "dependency_failed",
                                  "aborted", "aborted"])
                self.assertEqual((batch.executed, batch.reused, batch.skipped), (1, 0, 4))


if __name__ == "__main__":
    unittest.main()
