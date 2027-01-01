"""First-call arithmetic, rejection and binding for ordinary Python functions."""
from pathlib import Path
from random import Random
import runpy
from tempfile import TemporaryDirectory
import unittest

from speedups.accelerator import Accelerator
from speedups.loops import accelerate, loop_method


def arrivals(a, b, p, c, d, q):
    start = range(a, b, p)
    stop = range(c, d, q)
    return sum(t in stop for t in start)


def short_first(a, b, p, c, d, q):
    start = range(a, b, p)
    stop = range(c, d, q)
    if len(start) > len(stop):
        start, stop = stop, start
    return sum(1 for t in start if t in stop)


def explicit(a, b, p, c, d, q):
    start = range(a, b, p)
    stop = range(c, d, q)
    seen = -3
    for t in start:
        if t in stop:
            seen += 1
    return seen


def shifted(a, b, p, c, d, q):
    start = range(a, b, p)
    stop = range(c, d, q)
    return sum(t + 1 in stop for t in start)


def serials(n, /, base=10, *, blank=-2):
    count = 9
    for number in range(n):
        while number:
            number, digit = divmod(number, base)
            count += blank + digit ** 3 - digit * 7
    return count


def separate(n, base):
    count = -31
    for number in range(n):
        cursor = number
        while cursor > 0:
            digit = cursor % base
            count -= 3 + digit ** 2
            cursor //= base
    return count


def decimal_places(n):
    total = 0
    for label in range(n):
        while label:
            label, digit = divmod(label, 10)
            total += 1
    return total


def mixed_bases(n, base):
    total = 0
    for label in range(n):
        while label:
            digit = label % base
            label //= 3
            total += digit
    return total


def wrong_digit(n):
    total = 0
    for label in range(n):
        while label:
            label, digit = divmod(label, 10)
            total += label + digit
    return total


def depart(steps, initial, links, prices):
    bill = -3
    stop = initial
    for _ in range(steps):
        bill += prices[stop]
        stop = links[stop]
    return bill


def arrive(steps, initial, links, prices):
    stop = initial
    bill = 5
    for _ in range(steps):
        stop = links[stop]
        bill -= prices[stop]
    return bill


def simultaneous(steps, initial, links, prices):
    stop = initial
    bill = 6
    for _ in range(steps):
        stop, bill = links[stop], bill + prices[stop]
    return bill


def wrong_index(steps, initial, links, prices):
    stop = initial
    bill = 0
    for i in range(steps):
        stop = links[stop]
        bill += prices[i]
    return bill


def cost(n, slope, pivot, offset=0):
    total = 9071250
    for week in range(n):
        orders = 2200000 + slope * week
        rate = 4 if (week - pivot) ** 2 <= offset else 7
        total += orders * rate * (week ** 2 - 1)
    return total


def statements(n, step, cap):
    charge = 7
    for x in range(n):
        if x * step >= cap:
            rate = 2 - x
        else:
            rate = x ** 2
        charge -= rate * (x + 1)
    return charge


def same_root(n, k):
    charge = 0
    for x in range(n):
        charge += 1 if (x - k) ** 2 == 0 else 0
    return charge


def too_wide(n, k):
    charge = 0
    for x in range(n):
        rate = x ** 3 if x < k else 1
        charge += x * rate
    return charge


def unsafe_branch(n, k):
    charge = 0
    for x in range(n):
        rate = 0 if x < k else x // (k - x)
        charge += rate
    return charge


class Routes(unittest.TestCase):
    def check(self, function, kind, *args, **kwargs):
        fast = accelerate(function)
        self.assertEqual(loop_method(fast, *args, **kwargs), kind)
        expected = function(*args, **kwargs)
        for value in (fast(*args, **kwargs),
                      Accelerator(verify=True).run_loop(function, *args, **kwargs),
                      Accelerator(strategy="direct").run_loop(function, *args, **kwargs)):
            self.assertIs(type(value), type(expected))
            self.assertEqual(value, expected)

    def huge(self, function, kind, expected, *args):
        self.assertEqual(loop_method(function, *args), kind)
        self.assertEqual(accelerate(function)(*args), expected)
        self.assertEqual(Accelerator(verify=True).run_loop(function, *args), expected)

    def test_timetable_signs_and_phases(self):
        rng = Random(773)
        for _ in range(50):
            a, c = rng.randrange(-1000, 1000), rng.randrange(-1000, 1000)
            p, q = rng.choice((-15, -4, 1, 3, 5)), rng.choice((-21, -2, 3, 10))
            args = a, a + 417*p, p, c, c + rng.randrange(-1, 900)*q, q
            for fn in (arrivals, short_first, explicit):
                self.check(fn, "meetings", *args)
        self.check(arrivals, "original", 0, 384, 1, 0, 800, 2)
        self.check(arrivals, "meetings", 0, 385, 1, 0, -2, 1)
        self.check(shifted, "original", 0, 800, 1, 0, 1000, 2)

    def test_timetable_boundaries(self):
        n = 10**15
        self.huge(arrivals, "meetings", n//10, n-1, -1, -2, 5, n, 10)
        self.huge(short_first, "meetings", 0, 0, n, 6, 1, n, 4)
        self.huge(arrivals, "meetings", n, 0, n, 1, n-1, -1, -1)
        for args in ((7, 5000, 0, 0, 30, 1), (0, 700, 1, 0, 90, 0)):
            self.assertEqual(loop_method(arrivals, *args), "original")
            with self.assertRaises(ValueError):
                accelerate(arrivals)(*args)
        args = (0, 400, 1, -(2**63-1), 2**63-1, 1)
        self.assertEqual(loop_method(short_first, *args), "original")
        with self.assertRaises(OverflowError):
            accelerate(short_first)(*args)

    def test_digits_at_boundaries(self):
        for base in (2, 3, 7, 10, 16, 36):
            for n in (385, 999, 1000, 1001, 1295, 1296, 1297):
                self.check(serials, "digits", n, base, blank=7)
                self.check(separate, "digits", n, base)
        self.check(serials, "digits", 999)
        self.check(mixed_bases, "original", 601, 4)
        self.check(wrong_digit, "original", 1000)
        self.check(serials, "original", 400, 37)
        self.check(serials, "original", 400, blank=True)
        self.check(serials, "original", 0, 0)
        self.assertEqual(loop_method(serials, 900, 1), "original")
        with self.assertRaises(ZeroDivisionError):
            accelerate(serials)(400, 0)

    def test_zero_has_no_digits(self):
        length = sum(9 * digits * 10**(digits - 1) for digits in range(1, 16))
        self.huge(decimal_places, "digits", length, 10**15)
        self.check(decimal_places, "original", -3)
        self.check(decimal_places, "original", 20)

    def test_charges_at_departure_and_arrival(self):
        for start in range(4):
            for n in (385, 790, 999):
                for fn in (depart, arrive, simultaneous):
                    self.check(fn, "walk", n, start, [1, 2, 3, 2], (11, -13, 17, 5))
        n = 10**15
        args = n, 0, [1, 2, 1], [99, -2, 8]
        self.huge(depart, "walk", -3+99+6*((n-2)//2)-2, *args)
        self.huge(arrive, "walk", 5-6*(n//2), *args)
        self.huge(simultaneous, "walk", 6+99+6*((n-2)//2)-2, *args)

    def test_table_is_checked_again(self):
        links, costs = [1, 0], [6, -4]
        run = accelerate(depart)
        self.assertEqual(run(600, 0, links, costs), 597)
        links[1], costs[1] = 1, -2
        self.assertEqual(run(600, 0, links, costs), 3 - 2*599)
        costs[1] = False
        self.assertEqual(loop_method(run, 600, 0, links, costs), "original")
        self.assertEqual(run(600, 0, links, costs), 3)
        self.check(depart, "original", 600, -1, links, [4, 3])
        self.check(depart, "original", 600, 0, [0, 2], [4, 3])
        self.check(depart, "original", 600, 0, [0], [10**8])
        self.check(wrong_index, "original", 400, 0, [0], [3]*400)
        with self.assertRaises(IndexError):
            run(600, 0, [2], [25])

    def test_custom_values_fall_back_once(self):
        seen = []
        class Tracked(list):
            def __getitem__(self, i):
                seen.append(i)
                return super().__getitem__(i)
        prices = Tracked([2])
        self.assertEqual(loop_method(depart, 500, 0, [0], prices), "original")
        self.assertFalse(seen)
        self.assertEqual(Accelerator(verify=True).run_loop(depart, 500, 0, [0], prices), 997)
        self.assertEqual(len(seen), 500)

    def test_price_thresholds(self):
        for k in (-5, 0, 1, 350, 699, 700, 701):
            for offset in (-1, 0, 1, 4, 10, 1024):
                self.check(cost, "price", 700, -3, k, offset=offset)
            self.check(statements, "price", 700, -2, -k)
            self.check(same_root, "price", 700, k)
        self.huge(same_root, "price", 1, 10**15, 10**15-1)
        self.huge(same_root, "price", 0, 10**15, 10**15)
        self.check(too_wide, "original", 500, 50)
        with self.assertRaises(ZeroDivisionError):
            accelerate(unsafe_branch)(500, 450)

    def test_binding(self):
        self.assertEqual(loop_method(serials, n=501), "original")
        self.assertEqual(loop_method(serials, 401, 10, base=3), "original")
        self.assertEqual(loop_method(serials, 401, 10, 3), "original")
        with self.assertRaises(TypeError):
            accelerate(serials)(n=500)
        wrapped = accelerate(serials)
        before = serials.__kwdefaults__
        try:
            serials.__kwdefaults__ = {"blank": 3}
            self.assertEqual(wrapped(617), serials(617))
            serials.__kwdefaults__ = {"blank": 3.5}
            self.assertEqual(loop_method(wrapped, 617), "original")
            self.assertIs(type(wrapped(617)), float)
        finally:
            serials.__kwdefaults__ = before

    def test_changed_builtins_source_and_code(self):
        text = ("def f(n):\n    s = 0\n    for x in range(n):\n"
                "        while x:\n            x, d = divmod(x, 10)\n"
                "            s += d\n    return s\n")
        with TemporaryDirectory() as temp:
            path = Path(temp) / "task.py"
            path.write_text(text)
            f = runpy.run_path(str(path))["f"]
            run = accelerate(f)
            self.assertEqual(loop_method(run, 700), "digits")
            path.write_text(text.replace("s += d", "s += 2*d"))
            self.assertIs(accelerate(f), f)
            f.__globals__["divmod"] = lambda x, d: (0, 7)
            self.assertEqual(loop_method(run, 700), "original")
            self.assertEqual(run(700), 699*7)
            f.__code__ = decimal_places.__code__
            self.assertEqual(loop_method(run, 700), "original")
            self.assertEqual(run(700), 699)


if __name__ == "__main__":
    unittest.main()
