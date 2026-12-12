"""Compare stored ledger row counts with one live charge pinning the front."""

import unittest

if __package__:
    from .limits import Controller
    from .lookup_bench import _Blocks32, _Deque, _Prefix
else:
    from limits import Controller
    from lookup_bench import _Blocks32, _Deque, _Prefix


class RetentionTests(unittest.TestCase):
    def test_pinned_charge_and_1024_full_refunds(self):
        for ledger in (None, _Deque, _Prefix, _Blocks32):
            with self.subTest(ledger=ledger):
                gate = Controller(units=2, unit_window=1, initial=2, maximum=2,
                                  adaptive=False, clock=lambda: 0.0)
                if ledger is not None:
                    gate._charges = ledger()
                pinned = gate.acquire(1)
                self.assertIsNotNone(pinned)
                for _ in range(1024):
                    ticket = gate.acquire(1)
                    self.assertIsNotNone(ticket)
                    gate.finish(ticket, actual=0)

                # Refresh all ledgers at the same instant, before any expiry.
                self.assertEqual(gate.available_units(), 1)
                self.assertEqual(gate.in_flight, 1)
                self.assertEqual(gate.delay(2), 1.0)
                self.assertEqual(len(gate._charges.rows), 1 if ledger is None else 1025)

                gate.finish(pinned, actual=0)
                self.assertEqual(gate.in_flight, 0)
                self.assertEqual(gate.available_units(), 2)
                self.assertEqual(gate.delay(2), 0.0)


if __name__ == "__main__":
    unittest.main()
