"""Deadline, cancellation and post-success measurement on the timer-only loop."""

import asyncio
import gc
import unittest
import weakref

if __package__:
    from .scheduler import Controller, Job, Pool, Throttled
    from .virtual import simulate
else:
    from scheduler import Controller, Job, Pool, Throttled
    from virtual import simulate


def clock():
    return asyncio.get_running_loop().time()


class AttemptBoundaries(unittest.TestCase):
    def test_expired_attempt_cannot_become_retry_success_or_other_error(self):
        async def run():
            measured = []
            tasks = []

            async def work(job):
                tasks.append(weakref.ref(asyncio.current_task()))
                try:
                    await asyncio.sleep(30)
                except asyncio.CancelledError:
                    await asyncio.sleep(.5)
                    if job.key == "retry":
                        raise Throttled(0)
                    if job.key == "error":
                        raise OSError("cleanup failed")
                    return 42

            def meter(job, value):
                measured.append(job.key)
                return 0

            gate = Controller(20, 10, initial=3, adaptive=False, clock=clock)
            async with Pool(work, gate, timeout=.25, actual_cost=meter) as pool:
                jobs = [Job(k, None, cost=2) for k in ("retry", "error", "return")]
                results = [out async for out in pool.results(jobs)]
            self.assertEqual(len(results), 3)
            for out in results:
                self.assertIsInstance(out.error, asyncio.TimeoutError)
                self.assertEqual((out.attempts, out.elapsed), (1, .75))
            self.assertEqual((pool.stats.failed, pool.stats.retries, pool.stats.throttled), (3, 0, 0))
            self.assertEqual((gate.in_flight, gate.available_units(), measured), (0, 4, []))
            return tasks, results

        tasks, results = simulate(run())
        gc.collect()
        self.assertTrue(results)
        self.assertFalse(any(t() is not None for t in tasks))

    def test_handle_cancellation_during_deadline_cleanup_does_not_free_slots(self):
        async def run():
            cleaning, release, stopped = asyncio.Event(), asyncio.Event(), asyncio.Event()

            async def work(job):
                if job.key == "next":
                    return stopped.is_set()
                try:
                    await asyncio.sleep(10)
                except asyncio.CancelledError:
                    cleaning.set()
                    await release.wait()
                    stopped.set()
                    raise

            gate = Controller(initial=1, clock=clock)
            async with Pool(work, gate, timeout=.5, capacity=1) as pool:
                handle = await pool.submit(Job("first", None))
                await cleaning.wait()
                waiting = asyncio.create_task(pool.submit(Job("next", None)))
                try:
                    self.assertTrue(handle.cancel())
                    await asyncio.sleep(.25)
                    self.assertEqual((pool.pending, gate.in_flight), (1, 1))
                    self.assertFalse(waiting.done())
                finally:
                    release.set()
                self.assertTrue((await (await waiting)).unwrap())
            self.assertEqual((pool.stats.cancelled, pool.stats.succeeded), (1, 1))
            self.assertEqual((pool.pending, gate.in_flight), (0, 0))
        simulate(run())

    def test_external_cancellation_before_deadline_preserves_long_cleanup(self):
        async def run():
            started, cleaned = asyncio.Event(), asyncio.Event()

            async def work(job):
                started.set()
                try:
                    await asyncio.sleep(10)
                finally:
                    await asyncio.sleep(2)
                    cleaned.set()

            gate = Controller(clock=clock)
            async with Pool(work, gate, timeout=.5) as pool:
                handle = await pool.submit(Job("job", None))
                await started.wait()
                await pool.aclose(cancel=True)
                self.assertTrue(handle.cancelled())
                self.assertTrue(cleaned.is_set())
                self.assertEqual((clock(), pool.pending, gate.in_flight), (2, 0, 0))
        simulate(run())

    def test_cancelled_meter_fails_one_job_without_refund(self):
        async def run():
            measurement = asyncio.get_running_loop().create_future()
            measurement.cancel()
            calls = []

            def meter(job, value):
                return measurement.result() if job.key == "bad" else value

            async def work(job):
                calls.append(job.key)
                return 1

            gate = Controller(10, 10, initial=1, adaptive=False, clock=clock)
            async with Pool(work, gate, actual_cost=meter) as pool:
                bad = await pool.submit(Job("bad", None, cost=3))
                good = await pool.submit(Job("good", None, cost=2))
                result = await bad
                self.assertIsInstance(result.error, RuntimeError)
                self.assertIsNone(result.value)
                self.assertEqual((await good).unwrap(), 1)
            self.assertEqual(calls, ["bad", "good"])
            self.assertEqual((pool.stats.failed, pool.stats.succeeded, pool.stats.retries), (1, 1, 0))
            self.assertEqual((gate.in_flight, gate.available_units()), (0, 6))
        simulate(run())

    def test_timer_and_retry_round_up_on_a_coarse_clock(self):
        async def run():
            # Logical timers jump directly to the requested clock origin.
            await asyncio.sleep(float(2**53))
            starts = []

            async def work(job):
                starts.append(clock())
                if len(starts) == 1:
                    raise Throttled(2.5)
                await asyncio.sleep(10)

            gate = Controller(clock=clock)
            async with Pool(work, gate, timeout=2.5) as pool:
                row = await (await pool.submit(Job("x", None)))
            self.assertIsInstance(row.error, asyncio.TimeoutError)
            self.assertEqual(starts, [2**53, 2**53 + 4])
            self.assertEqual((row.attempts, row.elapsed), (2, 8))
        simulate(run())

    def test_inexact_integer_hint_is_rejected(self):
        for seconds in (2**53 + 3, 10**400):
            with self.assertRaises(ValueError):
                Throttled(seconds)

    def test_real_throttle_retries_with_fresh_deadline(self):
        async def run():
            calls = []

            async def work(job):
                calls.append(clock())
                if len(calls) == 1:
                    raise Throttled(0)
                await asyncio.sleep(.1875)
                return 42

            async with Pool(work, Controller(clock=clock), timeout=.25, retry_delay=.125) as pool:
                result = await (await pool.submit(Job("retry", None)))
            self.assertEqual((result.unwrap(), result.attempts, result.elapsed), (42, 2, .3125))
            self.assertEqual(calls, [0, .125])
        simulate(run())


if __name__ == "__main__":
    unittest.main()
