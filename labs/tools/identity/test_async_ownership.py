"""Coroutine ownership and cancellation at the dispatch boundary."""

import asyncio
import unittest

if __package__ and "." in __package__:
    from ..dispatch import Job, Operation, dispatch_async
else:
    from dispatch import Job, Operation, dispatch_async


TIMEOUT = 3  # Deadlock guard only.


async def drain(task):
    if not task.done():
        task.cancel()
    await asyncio.wait_for(asyncio.gather(task, return_exceptions=True), TIMEOUT)


class AsyncOwnershipTests(unittest.IsolatedAsyncioTestCase):
    async def test_suspended_result_stays_with_its_owner(self):
        ready = asyncio.Event()
        gate = asyncio.get_running_loop().create_future()

        async def load():
            ready.set()
            return await gate

        foreign = load()
        owner = asyncio.create_task(foreign)

        async def mistake(args):
            return foreign

        try:
            await asyncio.wait_for(ready.wait(), TIMEOUT)
            batch = await asyncio.wait_for(dispatch_async(
                [Job("a", "bad")], {"bad": Operation(mistake)}), TIMEOUT)
            self.assertEqual(batch.results[0].error, "invalid_result")
            gate.set_result(7)
            self.assertEqual(await asyncio.wait_for(owner, TIMEOUT), 7)
        finally:
            if not gate.done():
                gate.set_result(7)
            await drain(owner)

    async def test_running_coroutine_is_an_invalid_result(self):
        async def mistake(args):
            return asyncio.current_task().get_coro()

        jobs = [Job("a", "bad"), Job("b", "bad", depends_on=("a",))]
        batch = await asyncio.wait_for(dispatch_async(
            jobs, {"bad": Operation(mistake, pure=True)}), TIMEOUT)
        self.assertEqual([r.error for r in batch.results],
                         ["invalid_result", "dependency_failed"])

    async def test_second_cancel_preserves_cleanup(self):
        for pure in (True, False):
            with self.subTest(pure=pure):
                entered, hold = asyncio.Event(), asyncio.Event()
                cleaning, release, cleaned = asyncio.Event(), asyncio.Event(), asyncio.Event()

                async def work(args):
                    entered.set()
                    try:
                        await hold.wait()
                    finally:
                        cleaning.set()
                        await release.wait()
                        cleaned.set()

                task = asyncio.create_task(dispatch_async(
                    [Job("a", "work")], {"work": Operation(work, pure=pure)}))
                try:
                    await asyncio.wait_for(entered.wait(), TIMEOUT)
                    self.assertTrue(task.cancel())
                    await asyncio.wait_for(cleaning.wait(), TIMEOUT)
                    self.assertTrue(task.cancel())
                    await asyncio.sleep(0)
                    self.assertFalse(task.done())
                    release.set()
                    with self.assertRaises(asyncio.CancelledError):
                        await asyncio.wait_for(task, TIMEOUT)
                    self.assertTrue(cleaned.is_set())
                finally:
                    hold.set()
                    release.set()
                    await drain(task)

    async def test_cancel_queued_write_before_first_instruction(self):
        loop = asyncio.get_running_loop()
        if loop.get_task_factory() is not None:
            async def probe():
                pass
            marker = asyncio.create_task(probe())
            eager = marker.done()
            await marker
            if eager:
                self.skipTest("Eager tasks can run before create_task returns")

        events = []

        async def write(args):
            events.append("effect")

        # The coordinator is queued first. Its newly created child is queued
        # behind this cancellation callback on the ordinary event loop.
        task = asyncio.create_task(dispatch_async(
            [Job("a", "write")], {"write": Operation(write)}))
        cancel = loop.call_soon(lambda: events.append(task.cancel()))
        try:
            with self.assertRaises(asyncio.CancelledError):
                await asyncio.wait_for(task, TIMEOUT)
            self.assertEqual(events, [True])
        finally:
            cancel.cancel()
            await drain(task)


if __name__ == "__main__":
    unittest.main()
