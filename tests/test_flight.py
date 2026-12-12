import asyncio
import unittest
from collections import Counter
from unittest.mock import patch

from speedups import SingleFlight


class FlightTests(unittest.IsolatedAsyncioTestCase):
    async def test_burst_and_no_default_cache(self):
        calls = Counter()

        async def read(k):
            calls[k] += 1
            await asyncio.sleep(0)
            return (k, calls[k])

        async with SingleFlight(read) as pool:
            batch = await asyncio.gather(*(pool.get("x") for _ in range(160)))
            self.assertEqual(batch, [("x", 1)] * 160)
            self.assertEqual(pool.stats.joined, 159)
            self.assertEqual(await pool.get("x"), ("x", 2))
            self.assertEqual(pool.stats.started, 2)
            self.assertEqual(pool.stats.cached, 0)

    async def test_batch_limits_order_and_none(self):
        running = peak = 0

        async def read(k):
            nonlocal running, peak
            running += 1
            peak = max(running, peak)
            await asyncio.sleep(0)
            running -= 1
            return k * k if k else None

        data = [x % 23 for x in range(200)]
        async with SingleFlight(read, concurrency=3) as pool:
            self.assertEqual(await pool.get_many([]), [])
            self.assertEqual(await pool.get_many(iter(data)), [n*n or None for n in data])
            self.assertEqual(pool.stats.started, 23)
            self.assertEqual(pool.stats.batch_duplicates, 177)
            self.assertEqual(peak, 3)

    async def test_key_scopes_and_hash_collisions(self):
        class Key(str):
            def __hash__(self):
                return 0

        async def read(k):
            return str(k)

        async with SingleFlight(read) as pool:
            data = [Key(x) for x in ("team-a/7", "team-b/7", "team-a/7")]
            self.assertEqual(await pool.get_many(data), list(map(str, data)))
            self.assertEqual(pool.stats.started, 2)

    async def test_invalidation_during_load(self):
        started, resume = asyncio.Event(), asyncio.Event()
        calls = 0

        async def read(k):
            nonlocal calls
            calls += 1
            original = calls
            if original == 1:
                started.set()
                await resume.wait()
            return original

        async with SingleFlight(read, ttl=60) as pool:
            old = asyncio.create_task(pool.get(1))
            await started.wait()
            pool.invalidate(1)
            self.assertEqual(await pool.get(1), 2)
            resume.set()
            self.assertEqual(await old, 1)
            self.assertEqual(await pool.get(1), 2)
            self.assertEqual(pool.stats.hits, 1)
            pool.clear()
            self.assertEqual(await pool.get(1), 3)

    async def test_lru_and_ttl(self):
        calls = Counter()

        async def read(k):
            calls[k] += 1
            return calls[k]

        async with SingleFlight(read, max_entries=2, ttl=60) as pool:
            self.assertEqual([await pool.get(k) for k in "abacb"], [1, 1, 1, 1, 2])
            self.assertEqual(pool.stats.cached, 2)
        async with SingleFlight(read, ttl=0.001) as pool:
            self.assertEqual(await pool.get("x"), 1)
            await asyncio.sleep(0.01)
            self.assertEqual(await pool.get("x"), 2)

    async def test_failures_are_shared_once_and_can_retry(self):
        count = 0

        async def read(k):
            nonlocal count
            count += 1
            if count == 1:
                raise ValueError("temporary failure")
            return 17

        async with SingleFlight(read, ttl=60) as pool:
            answers = await asyncio.gather(*(pool.get(2) for _ in range(5)), return_exceptions=True)
            self.assertTrue(all(isinstance(x, ValueError) for x in answers))
            self.assertEqual(pool.stats.failures, 1)
            self.assertEqual(await pool.get(2), 17)
            self.assertEqual(count, 2)

    async def test_waiter_cancellation_leaves_peer_running(self):
        ready, go = asyncio.Event(), asyncio.Event()

        async def read(k):
            ready.set()
            await go.wait()
            return 13

        async with SingleFlight(read) as pool:
            a, b = (asyncio.create_task(pool.get(7)) for _ in range(2))
            await ready.wait()
            a.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await a
            go.set()
            self.assertEqual(await b, 13)
            self.assertEqual(pool.stats.started, 1)

    async def test_no_waiters_cancels_work(self):
        ready, stopped = asyncio.Event(), asyncio.Event()

        async def read(k):
            try:
                ready.set()
                await asyncio.Future()
            finally:
                stopped.set()

        async with SingleFlight(read) as pool:
            task = asyncio.create_task(pool.get(7))
            await ready.wait()
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            await asyncio.wait_for(stopped.wait(), timeout=2)

    async def test_batch_error_does_not_cancel_another_caller(self):
        started, done = asyncio.Event(), asyncio.Event()

        async def read(k):
            if k == "bad":
                raise ValueError("bad input")
            started.set()
            await done.wait()
            return "ok"

        async with SingleFlight(read, concurrency=2) as pool:
            caller = asyncio.create_task(pool.get("good"))
            await started.wait()
            with self.assertRaises(ValueError):
                await pool.get_many(["good", "bad"])
            done.set()
            self.assertEqual(await caller, "ok")
            self.assertEqual(pool.stats.started, 2)

    async def test_close_and_reentry(self):
        async def read(k):
            return await pool.get(k)

        async with SingleFlight(read, concurrency=1) as pool:
            with self.assertRaises(RuntimeError):
                await asyncio.wait_for(pool.get("x"), 2)
        with self.assertRaises(RuntimeError):
            await pool.get("x")
        with self.assertRaises(RuntimeError):
            await pool.get_many([])
        await pool.aclose()
        self.assertEqual(pool.stats.active, 0)

    async def test_batch_snapshots_and_generators(self):
        ready, go = asyncio.Event(), asyncio.Event()

        async def read(key):
            ready.set()
            await go.wait()
            return None if not key else key * 10

        async with SingleFlight(read, concurrency=2) as pool:
            keys = [1, 2, 2, 0, 1]
            waiting = asyncio.create_task(pool.get_many(keys))
            await ready.wait()
            keys[:] = [93]
            go.set()
            self.assertEqual(await waiting, [10, 20, 20, None, 10])
            self.assertEqual(await pool.get_many(x for x in [2, 0, 0, 1, 2]),
                             [20, None, None, 10, 20])
            self.assertEqual(await pool.get_many(()), [])
            self.assertEqual(await pool.get_many(iter(())), [])
            self.assertEqual(pool.stats.batch_duplicates, 4)
            self.assertEqual(pool.stats.started, 6)

    async def test_expired_recent_value_loses_to_live_older_value(self):
        calls = Counter()

        async def read(k):
            calls[k] += 1
            return calls[k]

        loop = asyncio.get_running_loop()
        clock = [loop.time()]
        async with SingleFlight(read, max_entries=2, ttl=0.005) as pool:
            with patch.object(loop, "time", new=lambda: clock[0]):
                self.assertEqual(await pool.get("a"), 1)
                clock[0] += 0.004
                self.assertEqual(await pool.get("b"), 1)
                self.assertEqual(await pool.get("a"), 1)
                clock[0] += 0.002
                self.assertEqual(await pool.get("c"), 1)
                self.assertEqual(await pool.get("b"), 1)
                self.assertEqual(await pool.get("a"), 2)
                self.assertEqual(pool.stats.cached, 2)
                pool.invalidate("b")
                self.assertEqual(await pool.get("b"), 2)
                pool.clear()
                self.assertEqual(pool.stats.cached, 0)

    async def test_invalid_options(self):
        for params in ({"concurrency": 0}, {"max_entries": 0}, {"ttl": -1}, {"ttl": float("nan")}):
            with self.assertRaises(ValueError):
                SingleFlight(asyncio.sleep, **params)


if __name__ == "__main__":
    unittest.main()
