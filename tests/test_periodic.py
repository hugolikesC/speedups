"""Functional and growth checks for the one-call integer scheduler."""
from random import Random
import unittest

from speedups.accelerator import Accelerator
from speedups.periodic import advance


def loop(state, schedule, ticks):
    for i in range(ticks):
        rows = schedule[i % len(schedule)]
        state = tuple(sum(a*x for a, x in zip(row, state)) + row[-1] for row in rows)
    return state


class PeriodicTests(unittest.TestCase):
    def test_inventory(self):
        # Accumulate each updated stock level, including the last delivery.
        state = (10, 0)
        shifts = (((1, 0, 3), (1, 1, 3)), ((1, 0, -1), (1, 1, -1)))
        for n in (0, 1, 2, 7, 4000, 10**14):
            expected = (10+2*n, 2*n*n+23*n)
            for strategy in ("auto", "reuse", "direct"):
                engine = Accelerator(strategy=strategy, verify=True)
                self.assertEqual(engine.advance(state, shifts, 2*n), expected)
                self.assertEqual(engine.advance(state, shifts, 2*n+1),
                                 (13+2*n, expected[1]+13+2*n))

    def test_random_oracle(self):
        rng = Random(247181)
        engine = Accelerator(verify=True)
        for i in range(260):
            d = (i % 16)+1
            state = tuple(rng.randrange(-10, 11) for _ in range(d))
            schedule = tuple(tuple(tuple(rng.choice((-2,-1,0,0,0,1,1,2)) for _ in range(d+1))
                                   for _ in range(d)) for _ in range(1+i%7))
            ticks = rng.randrange(91)
            self.assertEqual(engine.advance(state, schedule, ticks), loop(state, schedule, ticks))

    def test_remainders_and_resets(self):
        state = (1, 12, -4)
        steps = (((0, 1, 0, 1), (0, 0, 1, -1), (1, 0, 0, 8)),
                 ((1, 0, 0, 3), (0, 0, 0, 2), (0, 0, -1, 1)))
        engine = Accelerator(verify=True)
        for n in (0,1,2,3,4,5,6,7,8,9,13,41,202,999):
            self.assertEqual(engine.advance(state, steps, n),loop(state, steps, n))
        engine.advance(state, steps, 10**15-1)

    def test_growth_limit(self):
        x2 = (((2,0),),)
        self.assertEqual(advance((1,),x2,4095), (1<<4095,))
        spiral = (((2, 1, 0), (1, 1, 0)),)
        shift = (((2, 0, 1), (0, -1, 0)),)
        for args in (((1,),x2,4096), ((1,),x2,10**15),
                     ((1,1),spiral,10**15), ((1,0),shift,10**15)):
            for strategy in ("auto","direct"):
                with self.assertRaises(OverflowError):
                    Accelerator(strategy=strategy).advance(*args)

    def test_invalid(self):
        ok = (((1,1),),)
        for args in (([],ok,1), ((True,),ok,1), ((1,),ok,False), ((1,),ok,-1),
                     ((1,),ok,10**15+1), ((1,),ok*17,0), ((1,),(),0),
                     ((1,),(((1,2,3),),),1), ((1,),(((1,True),),),0),
                     ((1,),(((1000001,0),),),1), ((1,),([1,0],),1),
                     ((1,)*17,ok,5), ((-1000001,),ok,1), ((1,),(((0.5,0),),),0)):
            with self.assertRaises(ValueError):
                advance(*args)


if __name__ == "__main__":
    unittest.main()
