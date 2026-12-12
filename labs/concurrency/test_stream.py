"""Event-driven checks for bounded asynchronous input and output."""

import asyncio
import unittest
from contextlib import aclosing

if __package__:
    from .scheduler import Controller, Job, Pool
else:
    from scheduler import Controller, Job, Pool


class StreamTests(unittest.IsolatedAsyncioTestCase):
    async def test_slow_pull_allows_delivery_then_close_stops_both_sides(self):
        pulling, running = asyncio.Event(), asyncio.Event()
        pull_cancelled, work_cancelled = asyncio.Event(), asyncio.Event()

        async def source():
            yield Job("fast", 1)
            yield Job("slow", 2)
            pulling.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                pull_cancelled.set()
                # Some sources return a final buffered item during cancellation.
                yield Job("late", 3)

        async def work(job):
            if job.key != "slow":
                if job.key == "fast":
                    await pulling.wait()
                    await running.wait()
                return job.payload
            running.set()
            try:
                await asyncio.Event().wait()
            finally:
                work_cancelled.set()

        control = Controller(10, 10, initial=2)
        async with Pool(work, control, capacity=3) as pool:
            async with aclosing(source()) as jobs, aclosing(pool.stream(jobs)) as stream:
                first = await asyncio.wait_for(anext(stream), 1)
                self.assertEqual(first.unwrap(), 1)
                self.assertFalse(pull_cancelled.is_set())
            self.assertTrue(pull_cancelled.is_set())
            await asyncio.wait_for(work_cancelled.wait(), 1)
        self.assertEqual((pool.stats.submitted, pool.stats.cancelled), (2, 1))
        self.assertEqual((pool.pending, control.in_flight), (0, 0))

    async def test_capacity_counts_finished_outputs_waiting_for_consumer(self):
        capacity = 3
        produced, finished, received = [], [], []
        first_batch_done = asyncio.Event()

        async def source():
            for i in range(18):
                produced.append(i)
                self.assertLessEqual(len(produced) - len(received), capacity)
                yield Job(str(i), i)

        async def work(job):
            finished.append(job.payload)
            self.assertLessEqual(len(finished) - len(received), capacity)
            if len(finished) == capacity:
                first_batch_done.set()
            return job.payload

        control = Controller(30, 30, initial=3)
        async with Pool(work, control, capacity=capacity) as pool:
            async with aclosing(source()) as jobs, aclosing(pool.stream(jobs)) as stream:
                first = await asyncio.wait_for(anext(stream), 1)
                # Suspend consumption while the rest of the batch finishes.
                await asyncio.wait_for(first_batch_done.wait(), 1)
                self.assertEqual(len(produced), capacity)
                received.append(first.unwrap())
                async for outcome in stream:
                    received.append(outcome.unwrap())
        self.assertEqual(received, finished)
        self.assertEqual(sorted(received), list(range(18)))

    async def test_source_error_cancels_submitted_work_and_keeps_pool_usable(self):
        started, stopped = asyncio.Event(), asyncio.Event()
        failure = LookupError("input interrupted")

        async def source():
            yield Job("pending", None)
            await started.wait()
            raise failure

        async def work(job):
            if job.key == "later":
                return "ok"
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                stopped.set()

        async with Pool(work, Controller(10, 10), capacity=2) as pool:
            async with aclosing(source()) as jobs, aclosing(pool.stream(jobs)) as stream:
                with self.assertRaises(LookupError) as caught:
                    await asyncio.wait_for(anext(stream), 1)
            self.assertIs(caught.exception, failure)
            await asyncio.wait_for(stopped.wait(), 1)
            later = await pool.submit(Job("later", None))
            self.assertEqual((await later).unwrap(), "ok")
        self.assertEqual((pool.stats.succeeded, pool.stats.cancelled), (1, 1))


if __name__ == "__main__":
    unittest.main()
