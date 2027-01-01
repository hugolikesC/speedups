"""A single short bound should not send an unrelated large price to analysis."""
import unittest
from unittest.mock import patch

from speedups import _loop_plan, loops
from speedups.accelerator import Accelerator


def tariff(price, n):
    total = 0
    for i in range(n):
        total += price*i
    return total


def earlier(price, n):
    p = price
    total = 0
    for i in range(n):
        total += p
        p += 1
    return total


def later(n, price):
    total = 0
    p = price
    for i in range(n):
        total += p
        p += 1
    return total


def assumed(price, n=10**12):
    total = 0
    for i in range(n):
        total += price+i
    return total


def overwritten(n, price):
    n = price
    total = 0
    for i in range(n):
        total += i
    return total


def overwritten_after(n, price):
    total = 0
    n = price
    for i in range(n):
        total += i
    return total


def fixed(n, price):
    total = 0
    for i in range(500):
        total += i * price
    return total


def shifted(n, price):
    total = 0
    for i in range(price, price+n):
        total += i
    return total


def grid(n, rows):
    total = 0
    for i in range(n):
        for j in range(rows):
            total += i+j
    return total


def invoke(n, callback):
    total = 0
    for i in range(n):
        total += callback(i)
    return total


class CountTests(unittest.TestCase):
    def setUp(self):
        self.engine = Accelerator(verify=True)

    def test_routing(self):
        if not loops._COUNTS:
            self.skipTest("runtime has no matching instruction templates")
        price = 10**10
        with patch.object(_loop_plan, "analyse", side_effect=AssertionError("unneeded read")):
            for n in (-10**20, -1, 0, 1, 8, 383, 384):
                for f, args in ((tariff, (price, n)), (earlier, (price, n)), (later, (n, price))):
                    with self.subTest(fn=f.__name__, n=n):
                        self.assertFalse(loops._short(f, args, {}))
                        self.assertTrue(loops._small_count(f, args, {}))
                        self.assertEqual(self.engine.run_loop(f, *args), f(*args))

    def test_existing_cheap_decision_runs_first(self):
        if loops._FOR is None:
            self.skipTest("the original quick check needs a known loop instruction")
        with patch.object(loops, "_small_count", side_effect=AssertionError("redundant check")):
            self.assertEqual(self.engine.run_loop(tariff, 10, 5), 100)

    def test_unsupported_runtime_falls_back(self):
        with patch.object(loops, "_COUNTS", {}):
            self.assertFalse(loops._small_count(tariff, (10**12, 2), {}))
            self.assertEqual(self.engine.run_loop(tariff, 10**12, 2), 10**12)

    def test_large_count_gets_arithmetic(self):
        price = 10**10
        for n in (385, 10**12+17):
            args = (price, n)
            self.assertFalse(loops._small_count(tariff, args, {}))
            self.assertIsNotNone(loops._plan(tariff, args, {}))
            self.assertNotEqual(loops.loop_method(tariff, *args), "original")
            self.assertEqual(self.engine.run_loop(tariff, *args), price*n*(n-1)//2)

    def test_never_guess_default_or_keyword(self):
        price = 7
        n = 10**12
        expected = n*(n-1)//2 + price*n
        for args, kw in (((price,), {}), ((), {"price": price}), ((price,), {"n": n})):
            self.assertFalse(loops._small_count(assumed, args, kw))
            self.assertNotEqual(loops.loop_method(assumed, *args, **kw), "original")
            self.assertEqual(self.engine.run_loop(assumed, *args, **kw), expected)

    def test_decline_ambiguous_or_multiple_bounds(self):
        for f in (fixed, shifted, grid, overwritten, overwritten_after):
            args = (2, 500)
            self.assertFalse(loops._small_count(f, args, {}), f.__name__)
            self.assertEqual(self.engine.run_loop(f, *args), f(*args))

    def test_exact_int_and_call_shape(self):
        class Int(int):
            def __le__(self, other):
                raise AssertionError("compared a subclass")

        for args in ((10**10,), (10**10, True), (10**10, Int(3)), (10**10, 3, 1)):
            self.assertFalse(loops._small_count(tariff, args, {}))
        self.assertEqual(self.engine.run_loop(tariff, 10**10, Int(3)), 3*10**10)
        with self.assertRaises(TypeError):
            self.engine.run_loop(tariff, 10**10, 3.0)

    def test_one_effect_sequence_and_exception(self):
        calls = []

        def callback(i):
            calls.append(i)
            if i == 2:
                raise ArithmeticError("sample")
            return i

        with self.assertRaisesRegex(ArithmeticError, "sample"):
            self.engine.run_loop(invoke, 8, callback)
        self.assertEqual(calls, [0, 1, 2])

    @unittest.skipUnless(loops._COUNTS, "no count templates on this runtime")
    def test_all_supported_positional_slots(self):
        # Only fixed test source with numeric indices is compiled here.
        # A price in another slot must not be mistaken for the count.
        names = [f"p{i}" for i in range(62)]
        prefixes = ("    total = 0\n", "    state = p0\n    total = 0\n",
                    "    total = 0\n    state = p0\n")
        checked = 0
        for prefix in prefixes:
            for slot, name in enumerate(names):
                body = (f"def f({', '.join(names)}):\n" + prefix +
                        f"    for i in range({name}):\n"
                        "        total += i\n"
                        "    return total\n")
                ns = {}
                exec(compile(body, "<count-test>", "exec"), ns)
                f = ns["f"]
                for n in (-1, 384, 385):
                    args = [10**10]*len(names)
                    args[slot] = n
                    self.assertEqual(loops._small_count(f, tuple(args), {}), n <= 384,
                                     (slot, prefix, n))
                    checked += 1
        self.assertEqual(checked, 558)

    def test_marker_disabled_after_initialisation(self):
        with patch.object(loops, "_FOR", None):
            self.assertFalse(loops._small_count(tariff, (10**10, 8), {}))
            self.assertEqual(self.engine.run_loop(tariff, 10**10, 8), 280_000_000_000)

    def test_direct_does_no_planning(self):
        with patch.object(loops, "_small_count", side_effect=AssertionError("planning")):
            self.assertEqual(Accelerator(strategy="direct").run_loop(tariff, 10**10, 2), 10**10)


if __name__ == "__main__":
    unittest.main()
