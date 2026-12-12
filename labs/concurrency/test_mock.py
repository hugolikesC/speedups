"""Fast local tests with a manually controlled clock and no wall-time delays."""

import asyncio
import hashlib
import math
import random
import unittest

if __package__:
    from .mock import MockDevice
else:
    from mock import MockDevice


class Clock:
    now = 0.0

    def __call__(self):
        return self.now

    async def sleep(self, delay):
        self.now += delay

    def device(self, **kwargs):
        return MockDevice(clock=self, sleep=self.sleep, **kwargs)


class DeviceTests(unittest.IsolatedAsyncioTestCase):
    async def test_script_copies_inputs_and_charges_admissions(self):
        clock = Clock()
        delays = {"a": [4, 0]}
        latencies = {"a": 2}
        device = clock.device(
            retry_after_by_job=delays, latency_by_job=latencies, units_limit=9
        )
        latencies["a"] = 0
        delays["a"].clear()
        too_big = await device.run("a", cost=10)
        self.assertEqual((too_big.status, too_big.retry_after), (413, None))
        for wait in (4, 0):
            response = await device.run("a", cost=3, payload=b"abc")
            self.assertEqual((response.status, response.retry_after), (429, wait))
            self.assertEqual((response.latency, response.result), (2, b""))
            self.assertEqual(device.events[-1].timestamp, clock.now)
            self.assertEqual(device.events[-1].reason, "scripted")
            clock.now += response.retry_after
        ok = await device.run("a", cost=3, payload=b"abc")
        self.assertEqual((ok.status, ok.retry_after, ok.attempt), (200, None, 4))
        self.assertEqual(ok.result, hashlib.sha256(b"abc").digest())
        self.assertEqual(device.attempts, {"a": 4})
        self.assertEqual((device.admitted, device.completed, device.reserved_units), (3, 3, 9))
        self.assertEqual((device.succeeded, device.rejected, clock.now), (1, 1, 10))

    async def test_retry_hint_reaches_the_window_boundary_after_rounding(self):
        clock = Clock()
        device = clock.device(operations_limit=1, operation_window=.9, latency=0)
        self.assertEqual((await device.run("a")).status, 200)
        clock.now = .2
        retry = await device.run("b")
        self.assertEqual(retry.status, 429)
        clock.now += retry.retry_after
        self.assertGreaterEqual(clock.now, .9)
        self.assertEqual((await device.run("b")).status, 200)

    async def test_cost_and_operation_windows_have_independent_boundaries(self):
        clock = Clock()
        device = clock.device(
            operations_limit=2, operation_window=3, units_limit=9, unit_window=10, latency=0
        )
        for at, cost, wait, reason in [
            (0, 3, None, None),
            (1, 6, None, None),
            (2, 7, 9, "operations+units"),
            (3, 1, 7, "units"),
            (10, 3, None, None),
            (10, 1, 1, "units"),
            (11, 1, None, None),
            (11, 1, 2, "operations"),
            (13, 1, None, None),
        ]:
            clock.now = at
            response = await device.run("w", cost=cost)
            self.assertEqual(response.status, 200 if wait is None else 429)
            self.assertEqual((response.retry_after, device.events[-1].reason), (wait, reason))

    async def test_cancel_releases_slot_but_retains_charges_and_script_position(self):
        clock = Clock()
        started, release = asyncio.Event(), asyncio.Event()

        async def pause(delay):
            started.set()
            await release.wait()

        device = MockDevice(
            clock=clock, sleep=pause, latency=5, max_in_flight=1, units_limit=2,
            unit_window=3, retry_after_by_job={"x": [1]}
        )
        task = asyncio.create_task(device.run("x", cost=2))
        await started.wait()
        clock.now = 1
        blocked = await device.run("x")
        self.assertEqual((blocked.status, blocked.retry_after), (429, 4))
        self.assertEqual(device.events[-1].reason, "units+in_flight")
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(device.events[-1].kind, "cancel")
        self.assertEqual((device.cancelled, device.in_flight, device.peak_in_flight), (1, 0, 1))
        self.assertEqual((await device.run("x")).retry_after, 2)
        clock.now = 3
        release.set()
        response = await device.run("x")
        self.assertEqual((response.status, response.attempt), (200, 4))
        self.assertEqual((device.admitted, device.completed, device.reserved_units), (2, 1, 3))

    async def test_overlapping_same_labels_get_distinct_attempts(self):
        device = MockDevice(latency=0, max_in_flight=2, retry_after_by_job={"x": [1]})
        replies = await asyncio.gather(*(device.run("x") for _ in range(3)))
        self.assertEqual([(r.attempt, r.status) for r in replies], [(1, 429), (2, 200), (3, 429)])
        self.assertEqual((device.in_flight, device.peak_in_flight), (0, 2))
        self.assertEqual([event.kind for event in device.events],
                         ["start", "start", "reject", "finish", "finish"])

    async def test_sleep_failure_is_terminal_and_does_not_leak_slots(self):
        async def broken(delay):
            raise OSError("mock failure")

        device = MockDevice(sleep=broken)
        with self.assertRaisesRegex(OSError, "mock failure"):
            await device.run("bad")
        self.assertEqual((device.failed, device.in_flight, device.reserved_units), (1, 0, 1))
        self.assertEqual(device.events[-1].kind, "error")

    async def test_seeded_jitter_uses_per_job_admissions(self):
        async def sample(seed, interleave=False):
            device = Clock().device(seed=seed, latency=1, jitter=0.5, units_limit=10)
            values = []
            for _ in range(3):
                if interleave:
                    await device.run("other")
                    await device.run("x", cost=11)
                values.append((await device.run("x")).latency)
            return values

        values = await sample(42)
        self.assertEqual(values, await sample(42, True))
        self.assertNotEqual(values, await sample(43))
        self.assertTrue(all(1 <= x < 1.5 for x in values))
        self.assertEqual(len(set(values)), 3)

    async def test_rolling_windows_match_simple_reference_after_many_expiries(self):
        clock = Clock()
        device = clock.device(
            operations_limit=5, operation_window=4, units_limit=11, unit_window=7, latency=0
        )
        rng = random.Random(123)
        admitted = []
        for _ in range(500):
            clock.now += rng.choice([0, 0.5, 1, 2, 3])
            cost = rng.choice([1, 1, 2, 4, 6, 11, 12])
            response = await device.run("probe", cost=cost)
            if cost > 11:
                self.assertEqual(response.status, 413)
                continue
            # Try each possible release time against the raw admission log.
            candidates = {clock.now}
            for start, _ in admitted:
                for window in (4, 7):
                    if start + window > clock.now:
                        candidates.add(start + window)
            ready = min(
                t for t in candidates
                if sum(t < s + 4 for s, _ in admitted) < 5
                and sum(c for s, c in admitted if t < s + 7) + cost <= 11
            )
            if ready == clock.now:
                self.assertEqual(response.status, 200)
                admitted.append((clock.now, cost))
            else:
                self.assertEqual((response.status, response.retry_after), (429, ready - clock.now))
        self.assertGreater(device.admitted, 128)
        self.assertEqual(device.admitted, len(admitted))
        self.assertEqual(device.reserved_units, sum(c for _, c in admitted))
        self.assertEqual(device.reserved_units, sum(e.reserved_units for e in device.events))

    async def test_input_and_clock_validation(self):
        for kwargs in [
            {"latency": float("nan")}, {"operation_window": 0}, {"unit_window": -1},
            {"jitter": float("inf")}, {"operations_limit": True}, {"units_limit": 1.5},
            {"max_in_flight": 0}, {"retry_after_by_job": {"x": [-1]}},
            {"latency_by_job": {"": 3}}, {"seed": True}, {"latency": 10 ** 400},
        ]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                MockDevice(**kwargs)
        clock = Clock()
        clock.now = 2 ** 55
        device = clock.device(operations_limit=1, operation_window=1, latency=0)
        with self.assertRaises(TypeError):
            await device.run("x", payload="bad")
        for cost in [0, -1, 0.5, True]:
            with self.assertRaises(ValueError):
                await device.run("x", cost=cost)
        await device.run("x")
        self.assertEqual((await device.run("x")).retry_after, math.ulp(clock.now))
        clock.now = 0
        with self.assertRaisesRegex(ValueError, "monotonic"):
            await device.run("x")
        self.assertEqual(device.attempts, {"x": 2})


if __name__ == "__main__":
    unittest.main()
