"""Agreement, exact large totals and fallback for first-use loop forms."""
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest

from speedups.accelerator import Accelerator
from speedups.loops import accelerate, loop_method


def odd_sum(n, /, *, rise=2):
    return sum(rise*i+1 for i in range(n))


def remainder_sum(n, d):
    return sum((i-9) % d for i in range(n))


def slot_count(n, width, offset):
    return sum(1 for i in range(n) if i % width == offset)


def filtered(n, d, delta):
    result = 3
    for i in range(n):
        pos = (2*i-19) % d
        if pos < delta:
            result -= i
        else:
            result += 2
    return result


def triangle(n, h):
    return sum(1 for i in range(n) for j in range(h) if i+j<n)


def reverse(n, start, step):
    total = 0
    state = start
    for t in range(n, 0, -1):
        total += state
        state += step
        total += state-t
    return total


def trade(n, a, b, jump):
    low = a
    high = b
    paid = -4
    for i in range(n):
        low += jump
        if low < high:
            paid += low*i
        else:
            paid -= high
        high -= jump
        paid += high
    return paid


def dependent(n):
    item = 3
    s = 0
    for i in range(n):
        item += i
        s += item
    return s


def variable(n):
    return sum(i*j for i in range(n) for j in range(i))


def extra(n, *offsets):
    return sum(x for x in range(n))


def local_sum(n, sum):
    return sum(i for i in range(n))


def shift(begin, end, d, step):
    return sum(i % d for i in range(begin,end,step))


def computed_bounds(n, d):
    return sum(i % d for i in range(-n,n))


def staircase(n, step):
    state = 0
    result = 0
    for i in range(n):
        result += state
        state += step
        result += state
    return result


def select_fee(n, c):
    return sum(x if x<c else 3*x for x in range(n))


def repeats(n, base):
    return sum(i*base for i in range(n) for base in range(base))


class Forms(unittest.TestCase):
    def compare(self, fn, args, route):
        run = accelerate(fn)
        self.assertEqual(loop_method(run,*args),route)
        want = fn(*args)
        self.assertEqual(run(*args),want)
        self.assertEqual(Accelerator(verify=True).run_loop(fn,*args),want)

    def test_closed_forms_first(self):
        n = 10**15
        for fn,args,kind,want in [
            (odd_sum,(n,),"rounded",n*n),
            (triangle,(n,n),"grid",n*(n+1)//2),
            (remainder_sum,(n,10),"rounded",n//10*45),
            (slot_count,(n,8,3),"paired",n//8),
            (staircase,(n,1),"rounded",n*n),
        ]:
            with self.subTest(fn=fn.__name__):
                wrapped = accelerate(fn)
                self.assertEqual(loop_method(wrapped,*args),kind)
                self.assertEqual(wrapped(*args),want)

    def test_steps_and_branch_order(self):
        for jump in (-3,0,2):
            self.compare(trade,(781,4,80,jump),"rate")
            self.compare(reverse,(842,-11,jump),"rounded")
        self.compare(select_fee,(913,72),"rate")
        self.compare(filtered,(871,23,9),"paired")
        self.compare(shift,(-1000,1000,19,3),"rounded")
        self.compare(shift,(1000,-1000,5,-2),"rounded")

    def test_all_comparisons(self):
        with TemporaryDirectory() as base:
            for op in ("<","<=","==","!=",">=",">"):
                p = Path(base)/"residues.py"
                p.write_text("def hit(n,d,k):\n    return sum(x for x in range(n) "
                             f"if (-3*x+7) % d {op} k)\n",encoding="ascii")
                f = runpy.run_path(str(p))["hit"]
                run = accelerate(f)
                for d in (1,4,19):
                    for k in (-2*d,-1,0,d-1,d,d+1,3*d):
                        args = (478,d,k)
                        fallback = op in ("==","!=") and not 0 <= k < d
                        self.assertEqual(loop_method(run,*args),"original" if fallback else "paired")
                        self.assertEqual(run(*args),f(*args))

    def test_divisors_and_steps(self):
        run = accelerate(shift)
        for args in ((0,0,0,1), (-400,400,-7,2), (-320,320,9,-2), (-30,30,4,1)):
            self.assertEqual(loop_method(run,*args),"original")
            self.assertEqual(run(*args),shift(*args))
        with self.assertRaises(ZeroDivisionError):
            run(-741,741,0,1)
        with self.assertRaises(ValueError):
            run(-741,741,0,0)
        self.assertEqual(accelerate(slot_count)(0,0,2),0)
        # A descending range still advances the independent counter in
        # visit order. The charge on visit i is i+(i+1)-(n-i).
        n = 10**15
        self.assertEqual(loop_method(reverse,n,0,1),"powers")
        self.assertEqual(Accelerator(verify=True).run_loop(reverse,n,0,1), n*(n-1)//2)
        self.assertEqual(loop_method(reverse,n+1,0,1),"original")
        self.assertEqual(loop_method(reverse,n,0,True),"original")

    def test_binding_and_fallback(self):
        wrapped = accelerate(odd_sum)
        self.assertEqual(wrapped(721,rise=3),odd_sum(721,rise=3))
        self.assertEqual(loop_method(wrapped,800,rise=True),"original")
        self.assertIs(type(wrapped(800,rise=1.0)),float)
        with self.assertRaises(TypeError):
            wrapped(n=456)
        previous = odd_sum.__kwdefaults__
        try:
            odd_sum.__kwdefaults__ = {"rise": -2}
            self.assertEqual(wrapped(788),odd_sum(788))
        finally:
            odd_sum.__kwdefaults__ = previous
        self.compare(extra,(800,1,2),"original")
        self.compare(variable,(45,),"original")
        self.compare(dependent,(780,),"original")
        self.compare(computed_bounds,(801,7),"original")
        self.compare(local_sum,(755,lambda items: -1),"original")
        self.assertEqual(loop_method(repeats,801,2),"original")
        with self.assertRaises(UnboundLocalError):
            accelerate(repeats)(801,2)

    def test_dynamic_builtins_and_nested_code(self):
        with TemporaryDirectory() as base:
            path = Path(base)/"amount.py"
            code = "def total(n):\n    return sum(i*7 for i in range(n))\n"
            path.write_text(code,encoding="ascii")
            fn = runpy.run_path(str(path))["total"]
            fast = accelerate(fn)
            self.assertEqual(loop_method(fast,700),"rounded")
            fn.__globals__["sum"] = lambda items: 12
            self.assertEqual(loop_method(fast,700),"original")
            self.assertEqual(fast(700),12)
            del fn.__globals__["sum"]
            fn.__globals__["range"] = lambda n: (2,4)
            self.assertEqual(loop_method(fast,700),"original")
            self.assertEqual(fast(700),42)
            del fn.__globals__["range"]
            path.write_text(code.replace("*7","*8"),encoding="ascii")
            self.assertIs(accelerate(fn),fn)
            fn.__code__ = runpy.run_path(str(path))["total"].__code__
            self.assertEqual(loop_method(fast,700),"original")
            self.assertEqual(fast(700),fn(700))


if __name__ == "__main__":
    unittest.main()
