"""Deterministic tests for general I/O scheduling. No wall clock or I/O."""

import random
import unittest

if __package__:
    from .fair import FairQueue
else:
    from fair import FairQueue


class FairQueueTests(unittest.TestCase):
    def test_weighted_turns_and_fifo(self):
        weights = {"read": 3, "write": 2}
        queue = FairQueue(weights)
        weights["read"] = 100
        for i in range(60):
            queue.add(i, "read", 5)
            queue.add(i + 100, "write", 2)
            queue.add(i + 200, "sync", 1)
        for i in range(20):
            self.assertEqual(
                [queue.pop(5) for _ in range(6)],
                [3*i, 3*i + 1, 3*i + 2, 100 + 2*i, 101 + 2*i, 200 + i],
            )
        self.assertEqual(len(queue), 60)

    def test_heavy_head_under_replenished_light_traffic(self):
        queue = FairQueue(max_bypass=4)
        queue.add(0, "large", 8)
        for i in range(1, 4):
            queue.add(i, f"small-{i}", 1)
        # Start with all eight units busy. Release one unit each tick.
        available = 0
        for i in range(1, 5):
            available += 1
            self.assertEqual(queue.needed(), 1)
            self.assertEqual(queue.pop(available), i)
            available -= 1
            queue.add(i + 3, f"small-{(i - 1) % 3 + 1}", 1)
        for available in range(1, 8):
            self.assertEqual(queue.needed(), 8)
            self.assertIsNone(queue.pop(available))
        self.assertEqual(queue.pop(8), 0)
        self.assertEqual([queue.pop(1) for _ in range(3)], [5, 6, 7])
        self.assertIsNone(queue.needed())

    def test_polling_and_multiple_blocked_heads(self):
        queue = FairQueue(max_bypass=2)
        queue.add(1, "a", 9)
        queue.add(2, "b", 7)
        for key in range(3, 6):
            queue.add(key, "c", 2)
        for _ in range(20):
            self.assertIsNone(queue.pop(1))
        self.assertEqual(queue.pop(2), 3)
        self.assertEqual(queue.pop(2), 4)
        self.assertEqual(queue.needed(), 9)
        self.assertIsNone(queue.pop(7))
        self.assertTrue(queue.remove(1))
        self.assertEqual(queue.needed(), 7)
        self.assertIsNone(queue.pop(2))
        self.assertEqual(queue.pop(7), 2)
        self.assertEqual(queue.pop(2), 5)

    def test_cancellation_scopes_bypass_to_the_current_head(self):
        queue = FairQueue(max_bypass=1)
        for key in (1, 2, 3):
            queue.add(key, "a", 9)
        for key in (4, 5, 6):
            queue.add(key, "b", 1)
        self.assertEqual(queue.pop(1), 4)
        self.assertTrue(queue.remove(2))
        self.assertFalse(queue.remove(2))
        self.assertIsNone(queue.pop(1))
        self.assertTrue(queue.remove(1))
        self.assertEqual(queue.pop(1), 5)
        self.assertEqual(queue.needed(), 9)
        self.assertTrue(queue.remove(3))
        self.assertEqual(queue.pop(1), 6)
        self.assertFalse(queue)

    def test_strict_round_robin_and_external_retry(self):
        queue = FairQueue(max_bypass=0)
        queue.add(1, "a", 5)
        queue.add(2, "a", 1)
        queue.add(3, "b", 1)
        self.assertIsNone(queue.pop(1))
        self.assertEqual(queue.needed(), 5)
        self.assertEqual(queue.pop(5), 1)
        # The caller parks a retry. It consumes no queue position while parked.
        self.assertFalse(queue.remove(1))
        self.assertEqual(queue.pop(1), 3)
        queue.add(1, "a", 5)
        self.assertEqual(queue.pop(1), 2)
        self.assertEqual(queue.pop(5), 1)
        self.assertIsNone(queue.pop(5))

    def test_invalid_input_is_atomic(self):
        for invalid in (False, -1, 0, 1.5):
            with self.assertRaises(ValueError):
                FairQueue({"a": invalid})
        for invalid in (True, -1, 2.5):
            with self.assertRaises(ValueError):
                FairQueue(max_bypass=invalid)
        queue = FairQueue()
        queue.add(1, "a", 5)
        for args in ((1, "b", 1), (2, "", 1), (2, "a", 0), (2, "a", True),
                     (False, "b", 3), (3.5, "a", 1)):
            with self.assertRaises(ValueError):
                queue.add(*args)
        with self.assertRaises(ValueError):
            queue.remove(True)
        with self.assertRaises(ValueError):
            queue.pop(-1)
        self.assertEqual(len(queue), 1)
        self.assertEqual(queue.pop(5), 1)

    def test_random_cancellations_capacity_and_exact_threshold(self):
        rng = random.Random(43)
        queue = FairQueue({"0": 7, "4": 2}, max_bypass=2)
        ready = {}
        for i in range(1000):
            tenant = str(rng.randrange(8))
            cost = rng.randint(1, 20)
            ready[i] = (tenant, cost)
            queue.add(i, tenant, cost)
            if rng.randrange(4) == 0:
                key = rng.choice(list(ready))
                self.assertTrue(queue.remove(key))
                del ready[key]
            if ready:
                required = queue.needed()
                self.assertIsNone(queue.pop(required - 1))
                self.assertEqual(queue.needed(), required)
                units = required if i % 3 else rng.randrange(21)
                key = queue.pop(units)
                self.assertEqual(key is None, units < required)
                if key is not None:
                    tenant, cost = ready.pop(key)
                    self.assertLessEqual(cost, units)
                    self.assertFalse(any(k < key and t == tenant
                                         for k, (t, _) in ready.items()))
            self.assertEqual(len(queue), len(ready))
        while ready:
            del ready[queue.pop(20)]
        self.assertIsNone(queue.needed())


if __name__ == "__main__":
    unittest.main()
