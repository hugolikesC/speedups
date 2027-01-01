"""Compare shifted schedule arithmetic with direct counts and an independent check."""
from random import Random
import unittest

from speedups._clock_totals import equal, _prefix
from speedups.accelerator import Accelerator
from speedups.loops import accelerate, loop_method


def matches(n, a, b, m, u=0, v=0):
    return sum(((i+u)//a)%m == ((i+v)//b)%m for i in range(n))


def differences(n, a, b, m, u=0, v=0):
    return sum(((u+i)//a)%m != ((i-v)//b)%m for i in range(n))


def two_cycles(n, a, b, p, q):
    return sum((i//a)%p == (i//b)%q for i in range(n))


class ScheduleTests(unittest.TestCase):
    def test_signed_prefix_differences(self):
        for w,p in ((2,10),(9,27),(1,1),(5,5)):
            for i in range(-2*p-1,2*p+1):
                self.assertEqual(_prefix(i+1,w,p)-_prefix(i,w,p),int(i%p<w))

    def test_two_extreme_intervals(self):
        n = 10**15
        engine = Accelerator(verify=True)
        for a,b,m,u,v,want in ((1,1,n,n,-n,n), (1,1,n,-1,0,0), (1,n,3,0,0,(n+2)//3),
                               (n,n-1,n,0,0,n-1), (29,23,1,-n,n,n),
                               (1,2,n,0,0,1), (n,n,n,1,-1,n-2)):
            args = n,a,b,m,u,v
            self.assertEqual(loop_method(matches,*args),"clocks")
            self.assertEqual(engine.run_loop(matches,*args),want)
            self.assertEqual(accelerate(matches)(*args),want)
            self.assertEqual(loop_method(differences,n,a,b,m,u,-v),"clocks")
            self.assertEqual(engine.run_loop(differences,n,a,b,m,u,-v),n-want)

    def test_random_positive_and_negative_offsets(self):
        rng = Random(71031)
        fast = accelerate(matches)
        mismatch = accelerate(differences)
        for _ in range(120):
            n = rng.randint(385,1432)
            a,b,m = (rng.randint(1,59) for _ in range(3))
            u,v = rng.randint(-800,800),rng.randint(-800,800)
            args = n,a,b,m,u,v
            expected = matches(*args)
            self.assertEqual(loop_method(fast,*args),"clocks")
            self.assertEqual(fast(*args),expected)
            self.assertEqual(mismatch(n,a,b,m,u,-v),n-expected)
            self.assertEqual(equal(n,b,a,m,v,u,False),expected)
            self.assertEqual(equal(*args,True),expected)

    def test_small_and_irregular_calls(self):
        self.assertEqual(loop_method(matches,384,7,11,5),"original")
        self.assertEqual(loop_method(matches,385,7,11,5),"clocks")
        self.assertEqual(loop_method(two_cycles,901,1,3,7,8),"original")
        self.assertEqual(loop_method(two_cycles,901,1,3,7,7),"clocks")
        for a,b,m in ((0,1,2),(1,0,2),(1,1,0)):
            fn = accelerate(matches)
            self.assertEqual(loop_method(fn,600,a,b,m),"original")
            with self.assertRaises(ZeroDivisionError):
                fn(600,a,b,m)
            self.assertEqual(fn(0,a,b,m),0)
        for args in ((400,-1,3,4),(400,3,9,-4),(400,2,3,5,True)):
            self.assertEqual(loop_method(matches,*args),"original")
            self.assertEqual(accelerate(matches)(*args),matches(*args))


if __name__ == "__main__":
    unittest.main()
