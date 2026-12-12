"""A mock window must not advertise a release before its requested end."""
import unittest

if __package__:
    from .mock import MockDevice
else:
    from mock import MockDevice


class MockDeadlines(unittest.IsolatedAsyncioTestCase):
    async def test_partial_round_down(self):
        for options in (dict(operations_limit=1, operation_window=2.5),
                        dict(units_limit=1, unit_window=2.5)):
            with self.subTest(options=options):
                now = float(2**53)
                device = MockDevice(clock=lambda: now, latency=0, **options)
                self.assertEqual((await device.run("a")).status, 200)
                now += 2
                early = await device.run("b")
                self.assertEqual((early.status, early.retry_after), (429, 2))
                now += early.retry_after
                self.assertEqual((await device.run("b")).status, 200)

    async def test_inexact_clock_or_deadline_does_not_charge(self):
        async def unexpected_sleep(delay):
            self.fail("invalid time reached the simulated operation")

        for options in (dict(operation_window=1e308), dict(unit_window=1e308),
                        dict(latency=1e308)):
            with self.subTest(options=options):
                device = MockDevice(clock=lambda: 1e308, operations_limit=1,
                                    units_limit=1, sleep=unexpected_sleep, **options)
                with self.assertRaises(ValueError):
                    await device.run("x")
                self.assertEqual(device.attempts, {})
                self.assertEqual((device.admitted, device.reserved_units), (0, 0))
                self.assertEqual(device._operations.wait(1e308, 1), 0)
                self.assertEqual(device._units.wait(1e308, 1), 0)
        with self.assertRaises(ValueError):
            await MockDevice(clock=lambda: 2**53 + 3, sleep=unexpected_sleep).run("x")
