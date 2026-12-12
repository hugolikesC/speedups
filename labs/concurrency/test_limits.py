"""Offline tests. Run python3 -B -m unittest test_limits from this directory."""

import math
import random
import sys
import time
import unittest
from collections import deque

if __package__:
    from .limits import Controller
else:
    from limits import Controller


class Clock:
    now = 0.0

    def __call__(self):
        return self.now


def scan(rows, needed):
    """Independent earliest release for a list of live (expiry, cost) pairs."""
    for expiry, cost in rows:
        needed -= cost
        if needed <= 0:
            return expiry
    raise AssertionError("requested more than all live units")


def compare_delays():
    """Time blocked queries only. Run with
    python3 -B -c 'from test_limits import compare_delays; print(compare_delays())'
    """
    n = 4096
    rows = deque((i + n, 1 + i % 7) for i in range(n))
    total = sum(cost for _, cost in rows)
    clock = Clock()
    c = Controller(units=total, unit_window=n, clock=clock)
    for i, (_, cost) in enumerate(rows):
        clock.now = i
        c.finish(c.acquire(cost))
    queries = [total - (i * 137) % (total // 2) for i in range(512)]
    start = time.perf_counter()
    expected = [scan(rows, cost) - clock.now for cost in queries]
    middle = time.perf_counter()
    observed = [c.delay(cost) for cost in queries]
    end = time.perf_counter()
    if observed != expected:
        raise AssertionError("delay mismatch")
    return {"scan_seconds": middle - start, "controller_seconds": end - middle}


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()

    def test_optional_budgets(self):
        c = Controller(initial=2, clock=self.clock)
        self.assertIsNone(c.operations)
        self.assertEqual(c.units, sys.maxsize)
        a = c.acquire(sys.maxsize)
        self.assertEqual(c.available_units(), sys.maxsize)
        b = c.acquire(sys.maxsize)
        self.assertEqual(c.delay(1), math.inf)
        c.finish(a, status=429, retry_after=5)
        c.finish(b, actual=0)
        self.assertEqual(c.delay(1), 5)
        self.clock.now = 5
        self.assertEqual(c.available_units(), sys.maxsize)
        with self.assertRaises(ValueError):
            c.acquire(sys.maxsize + 1)
        self.assertIsNone(c._charges)
        self.assertIsNone(c._expiries)

        c = Controller(operations=1, clock=self.clock)
        c.finish(c.acquire(sys.maxsize))
        self.assertEqual(c.delay(1), 60)
        self.assertIsNone(c._charges)
        c = Controller(units=3, unit_window=5, clock=self.clock)
        c.finish(c.acquire(3), actual=1)
        self.assertEqual(c.available_units(), 2)
        self.assertEqual(c.delay(3), 5)
        self.assertIsNone(c._expiries)

    def test_compaction_and_out_of_order_refunds(self):
        c = Controller(units=5000, initial=256, maximum=256, unit_window=200,
                       clock=self.clock)
        tickets = []
        rows = []
        for i in range(200):
            self.clock.now = i
            cost = 1 + i % 9
            tickets.append(c.acquire(cost))
            rows.append((i + 200, cost))
        self.clock.now = 300
        # The first 101 rows have expired. Refund active rows after compaction,
        # including a zero cost, and close an already expired reservation.
        for index in (185, 134, 0, 101, 162, 199):
            actual = index % 2
            c.finish(tickets[index], actual=actual)
            rows[index] = (rows[index][0], actual)
        rows.append((500, 17))
        c.finish(c.acquire(17))
        for now in (300, 327, 381, 400):
            self.clock.now = now
            live = [row for row in rows if row[0] > now]
            available = 5000 - sum(cost for _, cost in live)
            self.assertEqual(c.available_units(), available)
            for needed in range(1, 5001 - available):
                self.assertEqual(c.delay(available + needed), scan(live, needed) - now)

    def test_positive_head_cannot_pin_unbounded_refunds(self):
        c = Controller(units=6, initial=3, clock=self.clock)
        c.finish(c.acquire(1))
        self.clock.now = 1
        held = c.acquire(3)
        for _ in range(1000):
            c.finish(c.acquire(1), actual=0)
            self.assertLessEqual(len(c._charges.rows), 2 * 2 + 64)
        self.assertEqual(c.delay(4), 61 - self.clock.now)
        c.finish(held, actual=1)
        self.assertEqual(c.available_units(), 4)
        self.assertEqual(c.delay(5), 60 - self.clock.now)
        self.assertEqual(c.delay(6), 61 - self.clock.now)

    def test_independent_windows_and_explicit_reconciliation(self):
        c = Controller(2, 10, initial=3, window=4, unit_window=8, clock=self.clock)
        first = c.acquire(6)
        self.clock.now = 1
        second = c.acquire(4)
        self.assertIsNone(c.acquire(1))
        c.finish(second, actual=2)
        self.assertEqual(c.available_units(), 0)
        self.assertEqual(c.delay(2), 3)
        self.assertEqual(c.delay(9), 8)
        self.clock.now = 4
        self.assertEqual(c.available_units(), 2)
        self.assertEqual(c.delay(3), 4)
        self.clock.now = 8
        self.assertEqual(c.available_units(), 8)
        # The first charge has expired while the attempt was still running.
        c.finish(first, actual=0)
        self.assertEqual(c.available_units(), 8)
        self.clock.now = 9
        self.assertEqual(c.available_units(), 10)

    def test_congestion_wave_and_late_replies(self):
        c = Controller(100, 100, initial=8, clock=self.clock)
        wave = [c.acquire(1) for _ in range(8)]
        self.assertEqual(c.delay(1), math.inf)
        c.finish(wave[0], status=429, retry_after=3)
        self.assertEqual((c.in_flight, c.limit), (7, 4))
        for ticket in wave[1:5]:
            c.finish(ticket)
        self.assertEqual((c.in_flight, c.limit), (3, 4))
        self.clock.now = 1
        c.finish(wave[5], status=429, retry_after=5)
        self.assertEqual((c.delay(1), c.limit), (5, 4))
        self.clock.now = 6
        new = c.acquire(1)
        c.finish(new, status=429, retry_after=2)
        self.assertEqual(c.limit, 2)
        c.finish(wave[6], status=429, retry_after=1)
        self.assertEqual((c.limit, c.delay(1)), (2, 2))
        self.clock.now = 7
        c.finish(wave[7], status=429, retry_after=4)
        self.assertEqual((c.limit, c.delay(1)), (2, 4))
        self.assertIsNone(c.acquire(1))
        self.clock.now += c.delay(1)
        self.assertEqual(c.available_units(), 91)

    def test_growth_cap_errors_and_floor(self):
        c = Controller(50, 50, maximum=3, clock=self.clock)
        for status, expected in [(500, 1), (204, 2), (299, 2), (302, 2),
                                 (200, 3), (200, 3), (201, 3), (200, 3)]:
            c.finish(c.acquire(1), status=status)
            self.assertEqual(c.limit, expected)
        self.assertEqual(c.available_units(), 42)
        c.finish(c.acquire(1), status=429)
        self.assertEqual((c.delay(1), c.limit), (1, 1))
        self.clock.now = 1
        c.finish(c.acquire(1), status=429, retry_after=0, actual=0)
        self.assertEqual((c.delay(1), c.limit, c.available_units()), (0, 1, 41))

    def test_slow_start_ends_at_first_throttle(self):
        c = Controller(slow_start=True, maximum=8, clock=self.clock)
        for width in (1, 2, 4, 8):
            tickets = [c.acquire(1) for _ in range(width)]
            for ticket in tickets:
                c.finish(ticket)
            self.assertEqual(c.limit, min(8, 2 * width))
        old = [c.acquire(1) for _ in range(8)]
        c.finish(old[0], status=429, retry_after=0)
        for ticket in old[1:]:
            c.finish(ticket)
        self.assertEqual(c.limit, 4)
        for expected in (4, 4, 4, 5):
            c.finish(c.acquire(1))
            self.assertEqual(c.limit, expected)
        fixed = Controller(initial=2, slow_start=True, adaptive=False, clock=self.clock)
        fixed.finish(fixed.acquire(1))
        self.assertEqual(fixed.limit, 2)
        fixed.finish(fixed.acquire(1), status=429)
        self.assertEqual(fixed.limit, 2)

    def test_static_mode_keeps_retry_and_budget(self):
        c = Controller(3, 6, initial=2, adaptive=False, clock=self.clock)
        c.finish(c.acquire(2))
        c.finish(c.acquire(2))
        c.finish(c.acquire(2), status=429, retry_after=70)
        self.assertEqual((c.limit, c.delay(1)), (2, 70))
        self.clock.now = 60
        self.assertEqual(c.available_units(), 0)
        self.clock.now = 70
        self.assertEqual(c.available_units(), 6)

    def test_clock_resolution_cannot_erase_positive_windows(self):
        self.clock.now = float(2**53)
        c = Controller(operations=1, units=2, window=0.25, clock=self.clock)
        self.assertEqual((c.operations, c.units), (1, 2))
        c.finish(c.acquire(cost=1), actual=0)
        self.assertIsNone(c.acquire(1))
        self.assertEqual(c.delay(1), math.ulp(self.clock.now))
        self.clock.now += c.delay(1)
        self.assertEqual(c.available_units(), 2)

    def test_invalid_input_does_not_consume_or_close(self):
        for kwargs in (dict(window=0), dict(unit_window=math.inf), dict(slow_start=1),
                       dict(initial=4, maximum=3), dict(initial=True), dict(adaptive=0)):
            with self.assertRaises(ValueError):
                Controller(10, 10, **kwargs)
        c = Controller(10, 10, clock=self.clock)
        for value in (0, -1, 1.1, True, 11):
            with self.assertRaises(ValueError):
                c.acquire(value)
            with self.assertRaises(ValueError):
                c.delay(value)
        self.assertEqual(c.available_units(), 10)
        ticket = c.acquire(2)
        for kwargs in (dict(actual=3), dict(actual=-1), dict(retry_after=math.nan),
                       dict(retry_after=-1), dict(status=None)):
            with self.assertRaises(ValueError):
                c.finish(ticket, **kwargs)
            self.assertEqual(c.in_flight, 1)
        self.clock.now = -1
        with self.assertRaises(ValueError):
            c.finish(ticket)
        self.clock.now = 0
        c.finish(ticket, actual=1)
        with self.assertRaises(KeyError):
            c.finish(ticket)
        self.assertEqual(c.available_units(), 9)

    def test_against_independent_event_history(self):
        rng = random.Random(179)
        for operation_window, unit_window in ((3, 7), (7, 3), (4, 4)):
            self.clock.now = 0.0
            c = Controller(4, 13, initial=3, window=operation_window,
                           unit_window=unit_window, adaptive=False, clock=self.clock)
            events, active = [], {}
            cooldown = 0.0

            def allowance(at):
                if len(active) >= 3 or at < cooldown:
                    return 0
                if sum(at - start < operation_window for start, _ in events) >= 4:
                    return 0
                return 13 - sum(n for start, n in events if at - start < unit_window)

            for _ in range(200):
                self.clock.now += rng.choice((0, 0, 0.25, 1, 2))
                now = self.clock.now
                if active and rng.randrange(3):
                    ticket = rng.choice(list(active))
                    index = active.pop(ticket)
                    actual = rng.randint(0, events[index][1])
                    status = rng.choice((200, 200, 500, 429))
                    wait = rng.choice((0, 1, 2))
                    c.finish(ticket, actual=actual, status=status, retry_after=wait)
                    events[index][1] = actual
                    if status == 429:
                        cooldown = max(cooldown, now + wait)
                self.assertEqual(c.available_units(), allowance(now))
                cost = rng.randint(1, 8)
                # All events are on a quarter-second grid, all windows <= 7s.
                expected = next((j / 4 for j in range(29)
                                 if allowance(now + j / 4) >= cost), math.inf)
                self.assertEqual(c.delay(cost), expected)
                ticket = c.acquire(cost)
                self.assertEqual(ticket is not None, expected == 0)
                if ticket is not None:
                    active[ticket] = len(events)
                    events.append([now, cost])
                self.assertEqual(c.in_flight, len(active))


if __name__ == "__main__":
    unittest.main()
