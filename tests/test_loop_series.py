"""Check combined integer reductions, bindings, fallback and per-call validation."""
from random import Random
import unittest

from speedups.accelerator import Accelerator
from speedups.loops import accelerate, loop_method


def boxes(n, width, height, depth, *, price=3):
    total = 7
    for t in range(n):
        area = width * height
        total += area * depth
        width += 1
        height += 1
        depth += 1
    return total * price - 6


def bookings(n, people, growth, seats, fee=12):
    total = 5
    for t in range(n):
        total += (people + seats - 1) // seats
        people += growth
    return fee * total + 6


def transfers(n, station, links, zone, fee=7):
    total = 3
    here = station
    for t in range(n):
        there = links[here]
        if zone[there] != zone[here]:
            total += fee
        here = there
    return total


def printed(n, first, prices):
    return sum(prices[int(d)] for number in range(first, first+n) for d in str(number))


def available(n, requests, early, late, start=0):
    split = n // 2
    total = 9
    for day in range(n):
        cap = late if day >= split else early
        phase = (start + day) % 2
        total -= min(cap, requests[phase])
    return total


def dependent(n, x, y, step):
    total = 0
    for i in range(n):
        total += x*y
        x += y
        y += step
    return 3*total


def changes_divisor(n, x, y, step):
    total = 0
    for i in range(n):
        total += x//y
        x += 1
        y += step
    return 3*total


def square_price(n, x, y):
    total = 0
    for i in range(n):
        total += x*y
        x += 1
        y += 2
    return total*total


class SeriesTests(unittest.TestCase):
    def setUp(self):
        self.checked = Accelerator(verify=True)

    def example(self, kind, fn, args, want):
        fast = accelerate(fn)
        self.assertEqual(loop_method(fast, *args), kind)
        self.assertEqual(fast(*args), want)
        self.assertEqual(self.checked.run_loop(fn, *args), want)

    def test_long_series(self):
        n = 10**15
        self.example("counters", boxes, (n,0,0,0), 3*(7+(n*(n-1)//2)**2)-6)
        self.example("packs", bookings, (n,0,1,2), 12*(5+(n//2)**2)+6)
        self.example("changes", transfers, (n,0,[1,0],[1,2]), 3+n*7)
        digits = 1+sum(9*i*10**(i-1) for i in range(1,16))
        self.example("serials", printed, (n,0,[1]*10), digits)
        self.example("capacity", available, (n,[1,5],2,4), 9-2*n)

    def test_signed_counters_and_floor(self):
        rng = Random(120558)
        for i in range(36):
            n = rng.randrange(385,900)
            values = [rng.randint(-21,22) for _ in range(3)]
            args = (n,*values)
            self.example("counters", boxes, args, boxes(*args))
            args = (n,values[0],values[1],rng.randint(1,12),values[2])
            self.example("packs", bookings, args, bookings(*args))
        self.assertEqual(accelerate(boxes)(800,4,3,2,price=-2),boxes(800,4,3,2,price=-2))

    def test_endpoints_and_offsets(self):
        for n in (0,1,8,384,385,401,627,1093):
            kind = "original" if n <= 384 else "capacity"
            for start in (-7,0,3):
                args = n,[-4,32],-2,8,start
                self.example(kind, available, args, available(*args))
            for first in (0,1,9,90,998,10002):
                args = n,first,list(range(-5,5))
                self.example("original" if n <= 384 else "serials", printed, args, printed(*args))

    def test_table_contents_checked_each_time(self):
        links, labels = [1,2,1],[8,1,2]
        fn = accelerate(transfers)
        self.assertEqual(fn(610,0,links,labels),3+7*610)
        labels[2] = 1
        self.assertEqual(fn(610,0,links,labels),10)
        links[2] = 9
        self.assertEqual(loop_method(fn,610,0,links,labels),"original")
        with self.assertRaises(IndexError):
            fn(610,0,links,labels)
        prices = [0]*10
        serial = accelerate(printed)
        self.assertEqual(serial(411,0,prices),0)
        prices[0] = 9
        self.assertEqual(serial(411,0,prices),printed(411,0,prices))
        prices[8] = True
        self.assertEqual(loop_method(serial,411,0,prices),"original")

    def test_preserve_python_errors_and_unusual_arguments(self):
        for fn,args,exc in ((bookings,(501,1,2,0),ZeroDivisionError),
                            (available,(501,[4],1,2),IndexError),
                            (printed,(501,-1,[1]*10),ValueError),
                            (transfers,(501,0,[0],[]),IndexError),
                            (boxes,(501,1,2),TypeError)):
            self.assertEqual(loop_method(fn,*args),"original")
            with self.assertRaises(exc):
                accelerate(fn)(*args)
            with self.assertRaises(exc):
                self.checked.run_loop(fn,*args)
        with self.assertRaises(TypeError):
            accelerate(boxes)(500,1,2,3,depth=4)
        for args in ((500,1,2,3.5),(500,1,True,3)):
            self.assertEqual(loop_method(boxes,*args),"original")
            self.assertEqual(accelerate(boxes)(*args),boxes(*args))

    def test_changed_builtins_inside_and_outside_generators(self):
        for name,value,fn,args in (("int",lambda x: 1,printed,(455,0,list(range(10)))),
                                   ("str",lambda n: "23",printed,(455,6,list(range(10)))),
                                   ("min",max,available,(455,[2,4],1,2))):
            fast = accelerate(fn)
            self.assertNotEqual(loop_method(fast,*args),"original")
            fn.__globals__[name] = value
            try:
                self.assertEqual(loop_method(fast,*args),"original")
                self.assertEqual(fast(*args),fn(*args))
            finally:
                del fn.__globals__[name]

    def test_changing_rates_and_nonlinear_final_price_stay_ordinary(self):
        for fn,args in ((dependent,(456,2,3,4)), (changes_divisor,(456,12,4,2)),
                        (square_price,(512,2,5))):
            self.assertEqual(loop_method(fn,*args),"original")
            self.assertEqual(accelerate(fn)(*args),fn(*args))


if __name__ == "__main__":
    unittest.main()
