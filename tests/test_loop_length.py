"""Exercise counted range boundaries through both public loop entry points."""
from types import FunctionType
from unittest import TestCase, main
from unittest.mock import patch

from speedups.accelerator import Accelerator
from speedups.loops import accelerate, loop_method, _plan


def weighted(start, span, step=1):
    return sum(x*x for x in range(start, start+span, step))


def commuted(start, *, span=512):
    return sum(x for x in range(start, span+start))


def descending(start, span, step=-1):
    result = -7
    for i in range(start, start-span, step):
        result += i**3
    return result


def normal(start, stop, step):
    return sum(x*x for x in range(start, stop, step))


def fixed(start):
    return sum(x for x in range(start, start + 500))


def masked(start, n):
    return sum(start for start in range(start, start + n))


def signed(origin, width, gap):
    return sum(i for i in range(origin, origin-width, gap))


def both(a, n, b, m):
    return sum((x-y)**2 for x in range(a, a+n) for y in range(b, b-m, -1))


def inner_step(base, rows, step):
    return sum(i+j for i in range(base, base+rows) for j in range(1, 1+410, step))


def different(start, limit, span):
    return sum(i for i in range(start, limit+span))


def wrong_sign(start, span):
    return sum(i for i in range(start, span-start))


def complex_stop(start, span):
    return sum(i for i in range(start, start+span*2))


def nested(start, n, m):
    return sum(i+j for i in range(start, start+n) for j in range(i, i+m))


def shadowed(first, n):
    return sum(first+j for first in range(first, first+n) for j in range(0, 0+first))


def literal_step(first, n):
    return sum(k for k in range(first, first+n, 0))


def double(start):
    return sum(i for i in range(start, start+start))


def increasing(start, span, step):
    price = 2
    total = 3
    for k in range(start, start-span, step):
        total += price*k
        price += 1
    return total


class Lengths(TestCase):
    def setUp(self):
        self.engine = Accelerator(verify=True)

    def compare(self, fn, *args, accepted=True, **kwargs):
        method = loop_method(fn, *args, **kwargs)
        self.assertEqual(method != "original", accepted, (fn.__name__, args, kwargs, method))
        plan = _plan(fn, args, kwargs)
        request = plan.prepare(fn, args, kwargs) if plan is not None else None
        self.assertEqual(method, request[0] if request else "original")
        answer = fn(*args, **kwargs)
        self.assertEqual(self.engine.run_loop(fn, *args, **kwargs), answer)
        self.assertEqual(accelerate(fn)(*args, **kwargs), answer)

    def test_positive_and_negative_steps(self):
        for start in (0, -23, 10**10, -10**10):
            for step in (1, 2, 7, -1, -2, -7):
                span = 397 * step + (1 if step>0 else -1)
                self.compare(weighted, start, span, step)
                self.compare(descending, start, -span, step)
                self.compare(signed, start, -span, step)
                self.assertEqual(weighted(start, span, step), normal(start, start+span, step))

    def test_threshold_counts_visits(self):
        for length in (0, 1, 383, 384, 385):
            for step in (-3, 3):
                self.compare(weighted, -13, length*step, step, accepted=length>384)
                self.compare(weighted, 7, -length*step, step, accepted=False)
        self.compare(both, 3, 19, 8, 20, accepted=False)
        self.compare(both, 3, 19, 8, 21)
        self.compare(both, 3, 20, 8, 20)

    def test_commutation_and_aliases(self):
        self.compare(commuted, 50)
        self.compare(commuted, start=-10**9, span=700)
        self.compare(fixed, 0)
        self.compare(masked, 10, 500)
        self.compare(double, 855)

    def test_rectangle_and_mixed_limits(self):
        self.compare(both, -8, 31, 10**10, 17)
        self.compare(both, 10**9, 100, -10**9, 61)
        self.compare(both, 10**9, 500, -10**9, 0)
        self.compare(inner_step, 4, 12, 3)

    def test_counted_descending_counter(self):
        self.compare(increasing, 12, 1000, -2)
        self.compare(increasing, 10**10, 1000, -2)

    def test_only_same_start(self):
        self.compare(different, 2, 2, 700, accepted=False)
        self.compare(wrong_sign, 4, 600, accepted=False)
        self.compare(complex_stop, 5, 450, accepted=False)
        self.compare(nested, 4, 19, 23, accepted=False)
        self.compare(shadowed, 4, 40, accepted=False)

    def test_zero_step_and_skipped_inner_range(self):
        for fn, args in ((weighted,(5,700,0)), (inner_step,(2,1,0)), (literal_step,(12,500))):
            self.assertEqual(loop_method(fn, *args), "original")
            with self.assertRaises(ValueError):
                self.engine.run_loop(fn, *args)
            with self.assertRaises(ValueError):
                accelerate(fn)(*args)
        self.compare(inner_step, 3, 0, 0, accepted=False)

    def test_computed_stop_limit(self):
        self.compare(weighted, 10**15-512, 512)
        self.compare(weighted, 10**15-511, 512, accepted=False)
        self.compare(descending, -10**15+512, 512)
        self.compare(descending, -10**15+511, 512, accepted=False)
        self.compare(weighted, 10**15+1, 501, accepted=False)

    def test_special_arguments(self):
        class Different(int):
            def __radd__(self, other):
                return other+2
        arg = Different(800)
        self.compare(weighted, 23, arg, accepted=False)
        self.compare(weighted, True, 700, accepted=False)
        self.assertEqual(loop_method(weighted, 0, 500.0), "original")
        with self.assertRaises(TypeError):
            self.engine.run_loop(weighted, 0, 500.0)

    def test_local_builtins_are_respected(self):
        wrapper = accelerate(weighted)
        for name, value, answer in (("range",lambda *a:(1,2),5),("sum",lambda _:-1,-1)):
            with patch.dict(weighted.__globals__, {name:value}):
                self.assertEqual(loop_method(weighted, 12, 512), "original")
                self.assertEqual(wrapper(12, 512), answer)
                self.assertEqual(self.engine.run_loop(weighted, 12, 512), answer)

    def test_missing_builtin(self):
        f = FunctionType(weighted.__code__, {"__builtins__": {"sum": sum}},
                         weighted.__name__, weighted.__defaults__)
        self.assertEqual(loop_method(f, 2, 600), "original")
        with self.assertRaises(NameError):
            self.engine.run_loop(f, 2, 600)

    def test_nonmultiples_in_both_directions(self):
        for start in (10**10, -11):
            for step in (-8, -3, 2, 7):
                for count in (384,385):
                    for remainder in (0, 1, abs(step)-1):
                        distance = count * abs(step) - remainder
                        span = distance if step > 0 else -distance
                        self.compare(weighted, start, span, step, accepted=count>384)
                        self.compare(descending, start, -span, step, accepted=count>384)

    def test_large_span(self):
        start, n = 10**10, 10**12+17
        self.assertEqual(loop_method(weighted, start, n), "powers")
        def p(k):
            return k*(k-1)*(2*k-1)//6
        self.assertEqual(self.engine.run_loop(weighted, start, n), p(start+n)-p(start))


if __name__ == "__main__":
    main()
