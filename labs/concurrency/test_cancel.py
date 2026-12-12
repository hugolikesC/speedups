"""Cancellation, resource ownership and fairness on one local event loop."""

import asyncio
import gc
import unittest
import weakref

if __package__:
    from .scheduler import Controller, Job, Pool, Throttled
else:
    from scheduler import Controller, Job, Pool, Throttled


class _Payload:
    """Weak-referenceable marker for checking object lifetimes."""


async def _wait(event):
    """Use the timeout only as a watchdog for a broken synchronization path."""
    await asyncio.wait_for(event.wait(), 1)


async def _checkpoint():
    """Let previously queued callbacks run before inspecting state."""
    reached = asyncio.Event()
    asyncio.get_running_loop().call_soon(reached.set)
    await _wait(reached)


class CancellationTests(unittest.IsolatedAsyncioTestCase):
    async def test_cancel_before_dispatch_preserves_a_bypass(self):
        calls = []
        small_started = asyncio.Event()

        async def work(job):
            calls.append(job.key)
            small_started.set()

        control = Controller(20, 10, window=3600, adaptive=False)
        control.finish(control.acquire(8))
        async with Pool(work, control, capacity=3, max_bypass=1) as pool:
            large = await pool.submit(Job("a", None, cost=10, tenant="a"))
            skip = await pool.submit(Job("b", None, cost=1, tenant="b"))
            small = await pool.submit(Job("c", None, cost=1, tenant="c"))
            # All submissions and cancellation occur before the scheduler runs.
            self.assertTrue(skip.cancel())
            await _wait(small_started)
            self.assertEqual(calls, ["c"])
            self.assertTrue((await small).ok)
            large.cancel()
        self.assertEqual((pool.stats.attempts, pool.stats.cancelled), (1, 2))
        self.assertEqual(control.available_units(), 1)

    async def test_cancelled_worker_keeps_both_slots_through_cleanup(self):
        started, cleaning, release = asyncio.Event(), asyncio.Event(), asyncio.Event()
        calls = []

        async def work(job):
            calls.append(job.key)
            if job.key == "first":
                started.set()
                try:
                    await asyncio.Event().wait()
                except asyncio.CancelledError:
                    cleaning.set()
                    await release.wait()
            return job.key

        control = Controller(20, 20, initial=2, adaptive=False)
        async with Pool(work, control, capacity=1) as pool:
            first = await pool.submit(Job("first", None))
            await _wait(started)
            blocked = asyncio.create_task(pool.submit(Job("withdrawn", None)))
            next_job = asyncio.create_task(pool.submit(Job("next", None)))
            try:
                await _checkpoint()
                self.assertFalse(blocked.done())
                blocked.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await blocked
                self.assertTrue(first.cancel())
                self.assertFalse(first.cancel())
                await _wait(cleaning)
                self.assertFalse(next_job.done())
                self.assertEqual((pool.pending, control.in_flight), (1, 1))
                self.assertEqual(calls, ["first"])
            finally:
                release.set()
            replacement = await asyncio.wait_for(next_job, 1)
            self.assertEqual((await replacement).unwrap(), "next")
            self.assertTrue(first.cancelled())
        self.assertEqual((pool.pending, control.in_flight), (0, 0))
        self.assertEqual((pool.stats.submitted, pool.stats.cancelled), (2, 1))
        self.assertEqual((pool.stats.peak_pending, pool.stats.peak_running), (1, 1))

    async def test_repeated_cancellation_of_close_still_drains(self):
        started, cleaning, release = asyncio.Event(), asyncio.Event(), asyncio.Event()
        entering_close = asyncio.Event()

        async def work(job):
            started.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                cleaning.set()
                await release.wait()

        control = Controller(10, 10)
        async with Pool(work, control, capacity=1) as pool:
            handle = await pool.submit(Job("work", None))
            await _wait(started)
            waiting = asyncio.create_task(pool.submit(Job("waiting", None)))
            await _checkpoint()
            self.assertFalse(waiting.done())

            async def close():
                entering_close.set()
                await pool.aclose()

            closer = asyncio.create_task(close())
            try:
                await _wait(entering_close)
                closer.cancel()
                await _wait(cleaning)
                for _ in range(3):
                    closer.cancel()
                    await _checkpoint()
                    self.assertFalse(closer.done())
                    self.assertEqual((pool.pending, control.in_flight), (1, 1))
            finally:
                release.set()
            with self.assertRaises(asyncio.CancelledError):
                await closer
            with self.assertRaises(RuntimeError):
                await waiting
            self.assertTrue(handle.cancelled())
            self.assertEqual((pool.pending, control.in_flight), (0, 0))
            self.assertEqual(pool.stats.submitted, 1)
            with self.assertRaises(RuntimeError):
                await pool.submit(Job("late", None))

    async def test_exceptional_exit_cancels_running_and_queued_work(self):
        started, stopped = asyncio.Event(), asyncio.Event()
        calls = []

        async def work(job):
            calls.append(job.key)
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                stopped.set()

        control = Controller(10, 10, initial=1, maximum=1)
        with self.assertRaisesRegex(LookupError, "interrupted"):
            async with Pool(work, control) as pool:
                running = await pool.submit(Job("running", None))
                queued = await pool.submit(Job("queued", None))
                await _wait(started)
                raise LookupError("interrupted")
        self.assertEqual(calls, ["running"])
        self.assertTrue(stopped.is_set())
        self.assertTrue(running.cancelled() and queued.cancelled())
        self.assertEqual((pool.pending, control.in_flight), (0, 0))
        self.assertEqual((pool.stats.attempts, pool.stats.cancelled), (1, 2))

    async def test_cancel_parked_retry_releases_capacity_without_retrying(self):
        parked = asyncio.Event()

        class ObservedController(Controller):
            def finish(self, ticket, **kwargs):
                super().finish(ticket, **kwargs)
                if kwargs.get("status") == 429:
                    parked.set()

        async def throttle(job):
            raise Throttled(3600)

        control = ObservedController(10, 10)
        async with Pool(throttle, control, capacity=1) as pool:
            retry = await pool.submit(Job("retry", None))
            await _wait(parked)
            self.assertEqual((pool.pending, control.in_flight), (1, 0))
            self.assertTrue(retry.cancel())
            self.assertFalse(retry.cancel())
            # The shared pause remains active, but storage is available again.
            queued = await asyncio.wait_for(pool.submit(Job("queued", None)), 1)
            self.assertFalse(queued.done())
            queued.cancel()
        self.assertEqual((pool.stats.attempts, pool.stats.retries), (1, 0))
        self.assertEqual((pool.stats.cancelled, pool.pending), (2, 0))
        self.assertFalse(pool._delayed)

    async def test_repeated_cancellation_during_active_retry(self):
        running = asyncio.Event()
        attempts = []

        async def work(job):
            attempts.append(job.key)
            if len(attempts) == 1:
                raise Throttled(0)
            running.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                # Even a retryable failure during cleanup must stay cancelled.
                raise Throttled(3600)

        control = Controller(10, 10)
        async with Pool(work, control, retry_delay=1e-6) as pool:
            retry = await pool.submit(Job("retry", None))
            await _wait(running)
            self.assertTrue(retry.cancel())
            self.assertFalse(retry.cancel())
            self.assertFalse(retry.cancel())
        self.assertEqual(attempts, ["retry", "retry"])
        self.assertEqual((pool.stats.attempts, pool.stats.retries), (2, 1))
        self.assertEqual((pool.stats.cancelled, pool.stats.failed), (1, 0))
        self.assertEqual((control.in_flight, pool.pending), (0, 0))

    async def test_normal_exit_drains_in_weighted_fifo_order(self):
        calls = []

        async def work(job):
            calls.append(job.key)
            return job.key

        control = Controller(20, 20, initial=1, maximum=1)
        async with Pool(work, control, capacity=8, weights={"a": 2}) as pool:
            handles = [
                await pool.submit(Job(key, None, tenant=key[0]))
                for key in ("a1", "a2", "a3", "a4", "b1", "b2", "c1", "c2")
            ]
        self.assertEqual(calls, ["a1", "a2", "b1", "c1", "a3", "a4", "b2", "c2"])
        self.assertTrue(all(h.result().ok for h in handles))
        self.assertEqual((pool.stats.succeeded, pool.pending), (8, 0))

    async def test_closing_result_stream_bounds_input_and_cancels_siblings(self):
        all_started = asyncio.Event()
        produced, started = [], []

        def source():
            for i in range(1000):
                produced.append(i)
                yield Job(str(i), i)

        async def work(job):
            started.append(job.payload)
            if len(started) == 3:
                all_started.set()
            if job.payload == 0:
                await _wait(all_started)
                return "first"
            await asyncio.Event().wait()

        control = Controller(20, 20, initial=3, adaptive=False)
        async with Pool(work, control, capacity=3) as pool:
            stream = pool.results(source())
            try:
                first = await anext(stream)
                self.assertEqual(first.unwrap(), "first")
                self.assertEqual(produced, [0, 1, 2])
            finally:
                await stream.aclose()
        self.assertEqual((pool.stats.succeeded, pool.stats.cancelled), (1, 2))
        self.assertEqual((pool.pending, control.in_flight), (0, 0))

    async def test_completed_payloads_and_pool_can_be_collected(self):
        async def work(job):
            return job.key

        refs = []
        control = Controller(100, 100, initial=3, adaptive=False)
        async with Pool(work, control, capacity=3) as pool:
            for i in range(30):
                payload = _Payload()
                refs.append(weakref.ref(payload))
                handle = await pool.submit(Job(str(i), payload))
                del payload
                self.assertTrue((await handle).ok)
            await _checkpoint()
            gc.collect()
            self.assertFalse(any(ref() is not None for ref in refs[:-1]))
        # Keeping one completed handle must not pin the closed pool.
        pool_ref = weakref.ref(pool)
        del pool
        await _checkpoint()
        gc.collect()
        self.assertIsNone(pool_ref())
        self.assertEqual(handle.result().unwrap(), "29")

    async def test_reused_error_does_not_retain_previous_payloads_or_pool(self):
        shared = ValueError("incomplete read")

        async def work(job):
            raise shared

        refs = []
        async with Pool(work, Controller(100, 100), capacity=1) as pool:
            for i in range(32):
                payload = _Payload()
                refs.append(weakref.ref(payload))
                handle = await pool.submit(Job(str(i), payload))
                del payload
                outcome = await handle
                self.assertIs(outcome.error, shared)
            await _checkpoint()
            gc.collect()
            # The most recent outcome owns the last payload.
            self.assertFalse(any(ref() is not None for ref in refs[:-1]))
        pool_ref = weakref.ref(pool)
        del pool
        await _checkpoint()
        gc.collect()
        self.assertIsNone(pool_ref())

        # Repeatedly unwrapping a failed result must not grow a traceback chain.
        lengths = []
        for _ in range(4):
            try:
                outcome.unwrap()
            except ValueError as exc:
                self.assertEqual(exc.args, ("incomplete read",))
                length, frame = 0, exc.__traceback__
                while frame is not None:
                    length += 1
                    frame = frame.tb_next
                lengths.append(length)
            else:
                self.fail("unwrap returned a failed operation")
        self.assertEqual(lengths, [lengths[0]] * 4)

    async def test_reused_worker_cancellation_releases_payloads(self):
        for timeout in (None, 1):
            with self.subTest(timeout=timeout):
                await self._check_reused_cancellation(timeout)

    async def _check_reused_cancellation(self, timeout):
        stopped = asyncio.CancelledError("device stopped")

        async def work(job):
            raise stopped

        refs = []
        control = Controller(100, 100)
        async with Pool(work, control, capacity=1, timeout=timeout) as pool:
            for i in range(20):
                payload = _Payload()
                refs.append(weakref.ref(payload))
                handle = await pool.submit(Job(str(i), payload))
                del payload
                try:
                    await handle
                except asyncio.CancelledError:
                    self.assertTrue(handle.cancelled())
                else:
                    self.fail("a self-cancelled worker produced a result")
            await _checkpoint()
            gc.collect()
            self.assertFalse(any(ref() is not None for ref in refs))
        self.assertEqual((pool.stats.cancelled, pool.stats.failed), (20, 0))
        self.assertEqual((pool.pending, control.in_flight), (0, 0))


if __name__ == "__main__":
    unittest.main()
