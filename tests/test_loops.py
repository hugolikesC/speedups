"""First-call optimisation of existing functions and conservative fallback."""
import os
from pathlib import Path
import runpy
import tempfile
import unittest

from speedups.loops import accelerate, loop_method


@accelerate
def charges(n, /, cut=200, shift=1):
    """A signed rate with a changing price."""
    cost = 7
    for i in range(n):
        item = i + shift
        if item < cut:
            cost += item ** 2
        else:
            cost -= item + 2
    return cost


def packed(start, stop, stride, base, size):
    cost = 0
    for i in range(start, stop, stride):
        count = (i + base) // size
        cost += count * (count - 2 * i)
    return cost


def events(n, width):
    hits = 0
    for t in range(n):
        ready = t // width
        if ready > (t - 1) // width:
            hits += 1
    return hits


def combinations(options, h, cap):
    count = 0
    for x in range(1, options):
        for y in range(h):
            if x + y <= cap and y >= x:
                count += x * y
    return count


def squared(count):
    total = 0
    for i in range(count):
        total += i*i
    return total


def sum_index(count):
    total = 0
    for i in range(count):
        total += i
    return total


def hidden_error(n, d):
    total = 0
    for i in range(n):
        unused = i // d
        total += i
    return total


def changing(n):
    total = 0
    for i in range(n):
        total += i
        n += 1
    return total


def changing_price(n, step):
    total = 0
    for i in range(n):
        total += n
        n += step
    return total


def growing_step(n):
    total = 0
    for i in range(n):
        total += n
        n += n
    return total


def repeated(n):
    total = 0
    for i in range(n):
        if i % 2:
            total += 1
    return total


def feedback(n):
    total = 1
    for i in range(n):
        total += i - total
    return total


class LoopTests(unittest.TestCase):
    def test_rates_and_binding(self):
        self.assertEqual(charges.__name__,"charges")
        self.assertIn("changing price",charges.__doc__)
        self.assertEqual(loop_method(charges,1200),"rate")
        for args,kw in [((700,),{}),((701,50),{}),((702,),dict(shift=-4,cut=2))]:
            self.assertEqual(charges(*args,**kw),charges.__wrapped__(*args,**kw))
        for args,kw in [((450,1),dict(cut=5)),((),dict(n=900)),((900,),dict(unknown=1)),
                        ((),{}),((4,3,2,1),{})]:
            self.assertEqual(loop_method(charges,*args,**kw),"original")
            with self.assertRaises(TypeError):
                charges(*args,**kw)

    def test_signed_ranges(self):
        calc=accelerate(packed)
        for args in [(0,10000,3,-91,8),(3000,-200,-4,5,9),(-900,680,1,-28,23)]:
            self.assertEqual(loop_method(calc,*args),"rounded")
            self.assertEqual(calc(*args),packed(*args))
        for args in [(0,0,1,4,0),(1,100,-1,4,3),(0,1010,1,-8,-7)]:
            self.assertEqual(loop_method(calc,*args),"original")
            self.assertEqual(calc(*args),packed(*args))
        with self.assertRaises(ValueError):
            calc(0,12,0,0,1)
        with self.assertRaises(ZeroDivisionError):
            calc(0,900,1,9,0)

    def test_grid(self):
        calc=accelerate(combinations)
        for args in [(54,78,84),(122,38,102),(32,36,-5)]:
            self.assertEqual(loop_method(calc,*args),"grid")
            self.assertEqual(calc(*args),combinations(*args))
        self.assertEqual(calc(0,200,99),0)

    def test_large_examples(self):
        calc=accelerate(events)
        self.assertEqual(loop_method(calc,10**15,2),"paired")
        self.assertEqual(calc(10**15,2),5*10**14)
        square=accelerate(squared)
        n=10**15
        self.assertEqual(loop_method(square,n),"rounded")
        self.assertEqual(square(n),n*(n-1)*(2*n-1)//6)
        self.assertEqual(loop_method(square,n+1),"original")
        self.assertEqual(loop_method(square,8),"original")
        self.assertEqual(square(8),140)

    def test_range_is_fixed_before_a_counter_changes(self):
        from speedups.accelerator import Accelerator
        # Updating the local n cannot extend a range already constructed.
        # Check both an unused update and a value read on every iteration.
        for f,args,want in ((changing, (900,), 900*899//2),
                            (changing_price, (900,-3), 900**2-3*900*899//2)):
            fast = accelerate(f)
            self.assertEqual(loop_method(fast,*args),"counters")
            self.assertEqual(f(*args),want)
            self.assertEqual(fast(*args),want)
            self.assertEqual(Accelerator(verify=True).run_loop(f,*args),want)
        for n in (-2,0,1,384,385,1001):
            for step in (-7,0,5):
                self.assertEqual(accelerate(changing_price)(n,step),changing_price(n,step))
        # A custom addition may be observable, even when n goes unused.
        class Count(int):
            calls = 0
            def __add__(self, amount):
                Count.calls += 1
                return Count(int(self)+amount)
        wrapped = accelerate(changing)
        self.assertEqual(loop_method(wrapped,Count(410)),"original")
        self.assertEqual(wrapped(Count(410)),410*409//2)
        self.assertEqual(Count.calls,410)
        self.assertEqual(accelerate(growing_step)(401),growing_step(401))

    def test_preserve_semantics(self):
        for fn in (growing_step,repeated,feedback):
            self.assertIs(accelerate(fn),fn)
            self.assertEqual(loop_method(fn,900),"original")
        self.assertIs(accelerate(len),len)
        self.assertIs(accelerate(None),None)
        with self.assertRaises(ZeroDivisionError):
            accelerate(hidden_error)(901,0)
        self.assertEqual(accelerate(hidden_error)(0,0),0)
        self.assertEqual(loop_method(charges,600,shift=0.5),"original")
        self.assertEqual(charges(600,shift=0.5),charges.__wrapped__(600,shift=0.5))
        class Other(int):
            pass
        self.assertEqual(loop_method(charges,Other(600)),"original")
        self.assertEqual(loop_method(charges,600,shift=True),"original")

    def test_changed_implementation(self):
        fn=accelerate(squared)
        original=squared.__code__
        try:
            squared.__code__=sum_index.__code__
            self.assertEqual(loop_method(fn,510),"original")
            self.assertEqual(fn(510),sum_index(510))
        finally:
            squared.__code__=original

    def test_current_globals_and_defaults(self):
        fn=accelerate(sum_index)
        scope=sum_index.__globals__
        self.assertNotIn("range",scope)
        try:
            scope["range"]=lambda n: (42,15)
            self.assertEqual(loop_method(fn,901),"original")
            self.assertEqual(fn(901),57)
        finally:
            del scope["range"]
        f=charges.__wrapped__
        saved=f.__defaults__
        try:
            f.__defaults__=(77,-11)
            self.assertEqual(charges(900),f(900))
        finally:
            f.__defaults__=saved

    def test_missing_or_changed_source(self):
        original="def task(n):\n    s=0\n    for i in range(n):\n        s += i*3\n    return s\n"
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"source.py"
            path.write_text(original,encoding="utf-8")
            function=runpy.run_path(os.fspath(path))["task"]
            self.assertEqual(loop_method(function,800),"rounded")
            path.write_text(original.replace("i*3","i*4"),encoding="utf-8")
            self.assertIs(accelerate(function),function)
            path.unlink()
            self.assertIs(accelerate(function),function)

    def test_no_assumption_about_source_constants(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"typed.py"
            source="def price(n):\n    s=0.0\n    for i in range(n):\n        s += i\n    return s\n"
            path.write_text(source,encoding="utf-8")
            f=runpy.run_path(os.fspath(path))["price"]
            path.write_text(source.replace("0.0","0"),encoding="utf-8")
            self.assertIs(accelerate(f),f)
            self.assertIs(type(accelerate(f)(1000)),float)


def scaled(n, /, *, amount=3):
    s: int = 0
    for i in range(n):
        s += i * amount
    return s


def restored(fn):
    fn.__annotations__={"n": int}
    return fn


@restored
def annotated(n: int):
    s = 0
    for i in range(n):
        s += i
    return s


def distance(first, stop, step):
    s = 0
    for i in range(first, stop, step):
        s += (first-i)**2
    return s


def alias_divisor(n, d):
    total = 0
    for i in range(n):
        alias = d
        term = i // alias
        term = term + (i**+2)
        total += term
    return total


def rank_grid(n, h, step):
    s = 7
    for i in range(n):
        for j in range(0,h,step):
            if -1 <= i+j < n:
                s += i+j**3
    return s


def same_name(n):
    result = 0
    for n in range(n):
        result += n // +3
    return result


class EngineTests(unittest.TestCase):
    def test_engine(self):
        from speedups.accelerator import Accelerator
        checked = Accelerator(verify=True)
        direct = Accelerator(strategy="direct")
        for fn, args in ((charges.__wrapped__, (672,)), (packed, (4000, 0, -3, 10, 7)),
                         (events, (732, 14)), (combinations, (57, 88, 93))):
            self.assertNotEqual(loop_method(fn, *args), "original")
            self.assertEqual(checked.run_loop(fn, *args), direct.run_loop(fn, *args))
        self.assertEqual(checked.run_loop(charges.__wrapped__, 451, shift=3), charges(451, shift=3))
        self.assertEqual(checked.run_loop(events, 10**15, width=2), 5*10**14)

    def test_engine_calls_fallback_once(self):
        from speedups.accelerator import Accelerator
        seen = []

        def record(*, function, self):
            seen.append(function)
            return self

        engine = Accelerator(verify=True)
        self.assertIs(engine.run_loop(record, function=3, self=seen), seen)
        self.assertEqual(seen, [3])
        with self.assertRaises(TypeError):
            engine.run_loop(squared, unknown=999)
        with self.assertRaises(ZeroDivisionError):
            engine.run_loop(events, 999, 0)


class ReviewTests(unittest.TestCase):
    def test_keyword_only_binding(self):
        calc=accelerate(scaled)
        self.assertEqual(loop_method(calc,501),"rounded")
        self.assertEqual(calc(501),scaled(501))
        self.assertEqual(calc(501,amount=-6),scaled(501,amount=-6))
        with self.assertRaises(TypeError):
            calc(501,9)
        with self.assertRaises(TypeError):
            calc(n=501)
        saved=scaled.__kwdefaults__
        try:
            scaled.__kwdefaults__={"amount":4}
            self.assertEqual(calc(501),scaled(501))
            scaled.__kwdefaults__=None
            with self.assertRaises(TypeError):
                calc(501)
        finally:
            scaled.__kwdefaults__=saved

    def test_resolved_annotations(self):
        fast=accelerate(annotated)
        self.assertEqual(loop_method(fast,550),"rounded")
        self.assertIs(fast.__annotations__["n"],int)
        self.assertEqual(fast(550),annotated(550))

    def test_cancellation_near_start(self):
        fast=accelerate(distance)
        for args in [(1154,0,-3),(-1154,0,3),(12000,15,-7)]:
            self.assertEqual(loop_method(fast,*args),"rounded")
            self.assertEqual(fast(*args),distance(*args))

    def test_alias_and_reassignment(self):
        fast=accelerate(alias_divisor)
        self.assertEqual(loop_method(fast,900,3),"rounded")
        self.assertEqual(fast(900,3),alias_divisor(900,3))
        with self.assertRaises(ZeroDivisionError):
            fast(900,0)
        self.assertEqual(loop_method(same_name,1000),"rounded")
        self.assertEqual(accelerate(same_name)(1000),same_name(1000))

    def test_empty_and_singleton_stride(self):
        fast=accelerate(rank_grid)
        for args in [(410,0,101),(412,1,1001),(688,20,4)]:
            self.assertEqual(loop_method(fast,*args),"grid")
            self.assertEqual(fast(*args),rank_grid(*args))
        with self.assertRaises(ValueError):
            fast(620,0,0)
        self.assertEqual(fast(0,0,0),7)

    def test_declared_encoding(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/"example.py"
            s=("# coding: latin-1\n# café\ndef price(n):\n    s=0\n"
               "    for i in range(n):\n        s += i*2+1\n    return s\n")
            p.write_bytes(s.encode("latin-1"))
            fn=runpy.run_path(os.fspath(p))["price"]
            self.assertEqual(loop_method(fn,700),"rounded")
            self.assertEqual(accelerate(fn)(700),490000)


if __name__=="__main__":
    unittest.main()
