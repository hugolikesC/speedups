"""Integration checks on the real scheduler with a deterministic timer loop."""
import asyncio
import hashlib
import math
import random
import unittest
from contextlib import aclosing

if __package__:
    from .mock import MockDevice
    from .scheduler import Controller, Job, Pool, Throttled
    from .virtual import simulate
else:
    from mock import MockDevice
    from scheduler import Controller, Job, Pool, Throttled
    from virtual import simulate


def device_operation(device):
    async def perform(job):
        answer = await device.run(job.key, cost=job.cost, payload=job.payload)
        if answer.status == 429:
            raise Throttled(answer.retry_after)
        if answer.status != 200:
            raise IOError(answer.status)
        return answer.result
    return perform


def clock():
    return asyncio.get_running_loop().time()


class PoolTests(unittest.TestCase):
    def test_two_independent_rolling_windows(self):
        async def trial(seed):
            rng = random.Random(seed)
            size = rng.randint(16, 40)
            op_window, unit_window = rng.choice([(.375, .5), (.75, .25), (.25, .25)])
            ops, units = rng.randint(2, 10), rng.randint(7, 18)
            width = rng.randint(1, 8)
            capacity = rng.randint(1, 14)
            jobs = [
                Job(str(i), rng.getrandbits(64).to_bytes(8, 'little'),
                    rng.randint(1, units), str(rng.randrange(5)))
                for i in range(size)
            ]
            device = MockDevice(operations_limit=ops, units_limit=units,
                                operation_window=op_window, unit_window=unit_window,
                                max_in_flight=width, latency=.0625, jitter=.003, seed=seed)
            gate = Controller(ops, units, window=op_window, unit_window=unit_window,
                              initial=rng.randint(1, width), maximum=width, clock=clock)
            async with Pool(device_operation(device), gate, capacity=capacity,
                            max_bypass=rng.randrange(4)) as pool:
                done = [r async for r in pool.results(jobs)]
            self.assertEqual(len(done), size)
            self.assertEqual({r.job.key: r.unwrap() for r in done},
                             {j.key: hashlib.sha256(j.payload).digest() for j in jobs})
            self.assertEqual(device.rejected, 0)
            self.assertEqual(device.in_flight, 0)
            self.assertEqual(pool.pending, 0)
            self.assertEqual(gate.in_flight, 0)
            self.assertEqual(pool.stats.peak_pending, min(capacity, size))
            self.assertLessEqual(pool.stats.peak_running, min(width, capacity))
            self.assertEqual(pool.stats.attempts, size)
            self.assertEqual(pool.stats.charged_units, sum(j.cost for j in jobs))

            # A third, deliberately simple accounting method checks each prefix.
            starts = [e for e in device.events if e.kind == "start"]
            for i, event in enumerate(starts):
                now = event.timestamp
                self.assertLessEqual(
                    sum(e.timestamp + op_window > now for e in starts[:i+1]), ops
                )
                self.assertLessEqual(
                    sum(e.reserved_units for e in starts[:i+1]
                        if e.timestamp + unit_window > now), units
                )

        for seed in range(20):
            with self.subTest(seed=seed):
                simulate(trial(seed))

    def test_seeded_interruptions_under_both_budgets(self):
        async def scenario(seed):
            rng = random.Random(seed)
            count = 14
            device = MockDevice(latency=.03125, jitter=.01, seed=seed, max_in_flight=3,
                                retry_after_by_job={str(i): [.125] for i in range(0, count, 3)})
            gate = Controller(6, 12, window=.125, unit_window=.25,
                              initial=4, maximum=8, clock=clock)
            async with Pool(device_operation(device), gate, capacity=count,
                            max_attempts=3, max_bypass=seed % 4) as pool:
                handles = []
                for i in range(count):
                    job = Job(str(i), bytes([i]), rng.randint(1, 7), str(i % 3))
                    handle = await pool.submit(job)
                    handles.append(handle)
                    if rng.random() < .65:
                        asyncio.get_running_loop().call_later(rng.random(), handle.cancel)
                await asyncio.sleep(.5)
                await pool.aclose(cancel=seed % 3 == 0)
            self.assertTrue(all(f.done() for f in handles))
            self.assertEqual(pool.stats.cancelled, sum(f.cancelled() for f in handles))
            self.assertEqual(pool.stats.succeeded + pool.stats.failed + pool.stats.cancelled, count)
            self.assertEqual((pool.pending, gate.in_flight, device.in_flight), (0, 0, 0))
            self.assertLessEqual(device.peak_in_flight, 3)
            self.assertLessEqual(pool.stats.attempts, count * 3)
            for f in handles:
                if not f.cancelled() and f.result().ok:
                    row = f.result()
                    self.assertEqual(row.value, hashlib.sha256(row.job.payload).digest())

        for seed in range(12):
            with self.subTest(seed=seed):
                simulate(scenario(seed))

    def test_retry_does_not_occupy_a_slot_or_jump_the_queue(self):
        async def scenario():
            gate = Controller(20, 20, maximum=1, clock=clock)
            device = MockDevice(latency=.125, retry_after_by_job={"a": [.75]})
            async with Pool(device_operation(device), gate) as pool:
                results = [r async for r in pool.results(Job(k, b"") for k in "ab")]
            self.assertEqual([r.job.key for r in results], ["b", "a"])
            self.assertEqual([r.attempts for r in results], [1, 2])
            self.assertEqual(pool.stats.throttled, 1)
            self.assertEqual(pool.stats.retries, 1)
            self.assertEqual([e.timestamp for e in device.events if e.kind == "start"],
                             [0.0, .875, 1.0])
            self.assertEqual(results[-1].elapsed, 1.125)
        simulate(scenario())

    def test_overlapping_throttles_share_the_latest_cooldown(self):
        async def scenario():
            gate = Controller(100, 100, initial=8, maximum=8, clock=clock)
            device = MockDevice(latency=.125, retry_after_by_job={
                str(i): [dt] for i, dt in enumerate([.25, .75, .125, .5])
            })
            async with Pool(device_operation(device), gate) as pool:
                results = [r async for r in pool.results(Job(str(i), b"") for i in range(4))]
            self.assertEqual(pool.stats.attempts, 8)
            self.assertTrue(all(r.ok and r.attempts == 2 for r in results))
            self.assertEqual([e.timestamp for e in device.events if e.kind == "start"],
                             [0.0]*4 + [.875]*4)
            self.assertEqual(gate.limit, 5)
        simulate(scenario())

    def test_attempt_cap_and_local_backoff(self):
        async def scenario():
            times = []

            async def busy(job):
                times.append(clock())
                raise Throttled(0)

            gate = Controller(10, 10, clock=clock)
            async with Pool(busy, gate, retry_delay=.125, retry_cap=.25,
                            max_attempts=4) as pool:
                outcome = await (await pool.submit(Job("again", None)))
            self.assertEqual(times, [0, .125, .375, .625])
            self.assertEqual(outcome.attempts, 4)
            self.assertFalse(outcome.ok)
            self.assertEqual(pool.stats.failed, 1)
            self.assertEqual(pool.stats.retries, 3)
            self.assertGreaterEqual(gate.delay(1), .25)
            with self.assertRaises(Throttled):
                outcome.unwrap()
        simulate(scenario())

    def test_timeout_and_ordinary_failures_are_terminal(self):
        async def scenario():
            calls = []
            cleaned = []

            async def operate(job):
                calls.append(job.key)
                try:
                    if job.key == "slow":
                        await asyncio.sleep(100)
                    if job.key == "broken":
                        raise OSError("local failure")
                    return None
                finally:
                    cleaned.append(job.key)
            gate = Controller(100, 100, initial=3, clock=clock)
            async with Pool(operate, gate, timeout=.5) as pool:
                outcomes = [r async for r in pool.results(
                    Job(k, None) for k in ["slow", "broken", "nil"]
                )]
            self.assertEqual(outcomes[-1].job.key, "slow")
            by_name = {r.job.key: r for r in outcomes}
            self.assertIsNone(by_name["nil"].unwrap())
            self.assertIsInstance(by_name["broken"].error, OSError)
            self.assertIsInstance(by_name["slow"].error, asyncio.TimeoutError)
            self.assertEqual(clock(), .5)
            self.assertCountEqual(calls, cleaned)
            self.assertEqual(pool.stats.retries, 0)
            self.assertEqual(pool.stats.failed, 2)
            self.assertEqual(pool.stats.succeeded, 1)
        simulate(scenario())

    def test_lazy_bounded_input_and_explicit_generator_close(self):
        async def scenario():
            reads = []

            def source():
                for i in range(10_000):
                    reads.append(i)
                    yield Job("duplicate", i)

            async def operate(job):
                await asyncio.sleep(.125 if job.payload == 0 else 20)
                return job.payload

            gate = Controller(100, 100, initial=3, clock=clock)
            async with Pool(operate, gate, capacity=3) as pool:
                async with aclosing(pool.results(source())) as results:
                    first = await anext(results)
                    self.assertEqual(first.unwrap(), 0)
                    await asyncio.sleep(.125)
                    self.assertEqual(reads, [0, 1, 2])
            self.assertEqual(clock(), .25)
            self.assertEqual(pool.stats.cancelled, 2)
            self.assertEqual(gate.in_flight, 0)
        simulate(scenario())

    def test_reconciliation_releases_only_known_unused_units(self):
        async def scenario():
            gate = Controller(units=10, unit_window=1, maximum=1, clock=clock)
            started = []

            async def read(job):
                started.append((clock(), job.key))
                return job.payload

            def count(_job, data):
                if data is None:
                    raise Throttled(.125)  # a broken measurement cannot retry the work
                return len(data)

            async with Pool(read, gate, actual_cost=count) as pool:
                rows = [r async for r in pool.results([
                    Job("first", b"abc", 10), Job("next", b"data", 7),
                    Job("bad", b"too big", 3), Job("missing", None, 10),
                ])]
            self.assertEqual(started, [(0, "first"), (0, "next"), (0, "bad"), (1, "missing")])
            self.assertEqual(rows[1].unwrap(), b"data")
            self.assertIsInstance(rows[2].error, ValueError)
            self.assertIsInstance(rows[3].error, Throttled)
            self.assertEqual((pool.stats.attempts, pool.stats.charged_units), (4, 30))
            self.assertEqual((pool.stats.failed, pool.stats.retries), (2, 0))
            self.assertEqual(gate.available_units(), 0)

        simulate(scenario())

    def test_lifecycle_and_invalid_inputs(self):
        async def scenario():
            async def operate(job):
                return job.payload
            gate = Controller(3, 3, clock=clock)
            pool = Pool(operate, gate, capacity=1)
            with self.assertRaises(RuntimeError):
                await pool.submit(Job("early", 1))
            async with pool:
                with self.assertRaises(ValueError):
                    await pool.submit(Job("too big", 1, 4))
                class Unhashable(str):
                    __hash__ = None
                with self.assertRaises(TypeError):
                    await pool.submit(Job("invalid tenant", 1, tenant=Unhashable("a")))
                ok = await pool.submit(Job("ok", 10, 3))
            self.assertEqual(ok.result().unwrap(), 10)
            self.assertEqual(pool.stats.submitted, 1)
            await pool.aclose()
            with self.assertRaises(RuntimeError):
                await pool.__aenter__()
            with self.assertRaises(RuntimeError):
                await pool.submit(Job("late", 1))

        simulate(scenario())
        for field in ("max_attempts", "capacity", "retry_delay", "timeout"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                Pool(asyncio.sleep, Controller(1, 1), **{field: 0})
        for bad in (-1, 0, True, 1.5):
            with self.assertRaises(ValueError):
                Job("bad", None, bad)
        for bad in (-1, math.nan, math.inf, True):
            with self.assertRaises(ValueError):
                Throttled(bad)


if __name__ == "__main__":
    unittest.main()
