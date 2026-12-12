"""Offline regressions for binary64 clock deadlines and controller atomicity."""

import math
import sys
import unittest
from fractions import Fraction
from itertools import product

if __package__:
    from .limits import Controller, _deadline
else:
    from limits import Controller, _deadline


class DeadlineTests(unittest.TestCase):
    def test_least_representable_timestamp(self):
        tiny = math.ulp(0.0)
        high = sys.float_info.max
        values = (0.0, tiny, sys.float_info.min, 0.001, 0.25, 1.0, 2.5,
                  2.0**20, 2.0**53, 2.0**970, high / 2, high)
        for sign, start, duration in product((-1, 1), values, values):
            now = sign * start
            exact = Fraction(now) + Fraction(duration)
            if exact > high or (now < 0 and exact > now + high):
                with self.assertRaises(ValueError):
                    _deadline(now, duration)
            else:
                end = _deadline(now, duration)
                self.assertTrue(math.isfinite(end))
                self.assertGreaterEqual(end, exact)
                self.assertLess(math.nextafter(end, -math.inf), exact)

    def test_rounding_in_all_three_channels(self):
        origin = 2**53
        # Above this origin, adjacent binary64 clock readings differ by two.
        for channel in ("operations", "units", "cooldown"):
            for duration, wait in ((0.25, 2), (2, 2), (2.5, 4), (3, 4), (4, 4), (5, 6)):
                with self.subTest(channel=channel, duration=duration):
                    now = origin
                    gate = Controller(
                        operations=1 if channel == "operations" else None,
                        units=1 if channel == "units" else None,
                        window=duration, adaptive=False, clock=lambda: now,
                    )
                    ticket = gate.acquire(1)
                    if channel == "cooldown":
                        gate.finish(ticket, status=429, retry_after=duration)
                    else:
                        gate.finish(ticket)
                    self.assertEqual(gate.delay(1), wait)
                    now = float(origin + wait - 2)
                    self.assertEqual(gate.delay(1), 2)
                    self.assertIsNone(gate.acquire(1))
                    now = origin + wait
                    self.assertEqual(gate.delay(1), 0)
                    self.assertIsNotNone(gate.acquire(1))

    def test_clock_and_duration_integers_must_round_trip(self):
        for bad in (2**53 + 3, 10**400):
            with self.assertRaises(ValueError):
                Controller(window=bad)
            now = 2**53
            gate = Controller(clock=lambda: now)
            ticket = gate.acquire(1)
            with self.assertRaises(ValueError):
                gate.finish(ticket, status=429, retry_after=bad)
            now = bad
            with self.assertRaises(ValueError):
                gate.finish(ticket, status=429, retry_after=0)
            self.assertEqual(gate.in_flight, 1)
            now = float(2**53 + 4)
            gate.finish(ticket, status=429, retry_after=0)
            self.assertEqual(gate.delay(1), 0)
            self.assertIsNotNone(gate.acquire(1))

    def test_neither_budget_is_charged_if_a_deadline_overflows(self):
        high = sys.float_info.max
        for window, units_window in ((1, high), (high, 1)):
            gate = Controller(1, 7, window=window, unit_window=units_window,
                              clock=lambda: high / 2)
            with self.assertRaises(ValueError):
                gate.acquire(7)
            self.assertEqual(gate.in_flight, 0)
            self.assertEqual(gate.available_units(), 7)
            self.assertEqual(gate.delay(7), 0)

    def test_bad_retry_cannot_close_refund_or_cut_slots(self):
        now = sys.float_info.max / 2
        gate = Controller(units=7, initial=4, maximum=4, clock=lambda: now)
        ticket = gate.acquire(5)
        with self.assertRaises(ValueError):
            gate.finish(ticket, status=429, retry_after=sys.float_info.max, actual=0)
        self.assertEqual((gate.in_flight, gate.limit, gate.available_units()), (1, 4, 2))
        gate.finish(ticket, actual=3)
        self.assertEqual((gate.in_flight, gate.limit, gate.available_units()), (0, 4, 4))

    def test_unusable_wait_at_a_negative_origin(self):
        # The upward deadline would be finite, but subtracting the
        # negative origin from it overflows the clock's duration range.
        origin = -(2.0**970)
        gate = Controller(operations=1, window=sys.float_info.max, clock=lambda: origin)
        with self.assertRaises(ValueError):
            gate.acquire(1)
        self.assertEqual(gate.in_flight, 0)
        self.assertEqual(gate.delay(1), 0)
        gate = Controller(operations=1, window=sys.float_info.max, clock=lambda: -1.0)
        gate.finish(gate.acquire(1))
        self.assertEqual(gate.delay(1), sys.float_info.max)

    def test_last_finite_tick_and_zero_retry(self):
        # A one-second default would round back to the current time. Its
        # required upward correction has no finite representation.
        gate = Controller(clock=lambda: sys.float_info.max)
        ticket = gate.acquire(1)
        with self.assertRaises(ValueError):
            gate.finish(ticket, status=429)
        self.assertEqual(gate.in_flight, 1)
        gate.finish(ticket, status=429, retry_after=0)
        self.assertEqual(gate.delay(1), 0)
        self.assertIsNotNone(gate.acquire(1))


if __name__ == "__main__":
    unittest.main()
