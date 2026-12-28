"""Run python3 -B -m examples.check_payback from the source checkout."""
import unittest

from .payback import Comparison, check_labels, compare, inputs, original, prepare


class PaybackTests(unittest.TestCase):
    def test_thresholds(self):
        # A one-nanosecond saving each cycle exactly matches setup after ten.
        cost = Comparison(4, 6, (20, 5), (22, 1))
        self.assertEqual(cost.first_win, 11)
        self.assertIs(cost.choose(original, prepare, 10), original)
        self.assertIs(cost.choose(original, prepare, 11), prepare)
        self.assertEqual(Comparison(2, 0, (9,), (8,)).first_win, 5)
        self.assertEqual(Comparison(0, 0, (1,), (0,)).first_win, 1)
        for ns in (10, 12):
            cost = Comparison(0, 0, (10,), (ns,))
            self.assertIsNone(cost.first_win)
            self.assertIs(cost.choose(original, prepare, 10**30), original)
        for invalid in (True, 1.5, 0, -1):
            with self.assertRaises(ValueError):
                cost.choose(original, prepare, invalid)

    def test_measurement(self):
        elapsed = 0
        order = []

        def direct(n):
            nonlocal elapsed
            order.append("D")
            elapsed += n
            return ((str(n),),)

        def fast(n):
            nonlocal elapsed
            order.append("P")
            elapsed += 3
            return ((str(n),),)

        def build():
            nonlocal elapsed
            elapsed += 11
            return fast

        plan, cost = compare(direct, build, [8, 2], check_labels, clock=lambda: elapsed)
        self.assertIs(plan, fast)
        self.assertEqual("".join(order), ("DP" + "DPPD" * 4) * 2)
        self.assertEqual(cost, Comparison(11, 144, (16, 4), (6, 6)))
        self.assertEqual(cost.first_win, 39)

    def test_wrong_answer(self):
        for wrong_call in (1, 9):
            calls = 0

            def wrong(job):
                nonlocal calls
                calls += 1
                return (("bad",),) if calls == wrong_call else original(job)

            with self.assertRaises(AssertionError):
                compare(original, lambda: wrong, [inputs(5, 32, 113)], check_labels)
        for value in ([], ([],), ((1,),)):
            with self.assertRaises(AssertionError):
                check_labels(value, value)
        with self.assertRaises(ValueError):
            compare(original, lambda: original, [], check_labels)

    def test_example(self):
        sample = inputs(7, 640, 19)
        plan, cost = compare(original, prepare,
                             [inputs(5, 32, 113), inputs(6, 704, 21)], check_labels)
        for cycles in (1, 10**6):
            check_labels(original(sample), cost.choose(original, plan, cycles)(sample))
        self.assertEqual(original((("  CAFÉ ", "Cafe\u0301"),)), (("café", "café"),))


if __name__ == "__main__":
    unittest.main()
