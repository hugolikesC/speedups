"""Charges selected by comparing two rounded quantities."""
from operator import eq, ne, lt, le, gt, ge
from random import Random
import unittest

from speedups.paired import paired_sum
from speedups.accelerator import Accelerator

OPS = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}
N = 10**15
UNIT = (1,)+(0,)*9
ZERO = (0,)*10
CUBE = (0,)*9 + (1,)
LEFT, RIGHT = (1, 0, 2), (1, -1, 2)


def value(c, x, y):
    return sum(k*t for k,t in zip(c, (1,x,y,x*x,x*y,y*y,x**3,x*x*y,x*y*y,y**3)))


def simple(n, left, relation, right, yes, no):
    a,b,d = left
    p,q,r = right
    result = 0
    for x in range(n):
        y = (a*x+b)//d
        z = (p*x+q)//r
        result += value(yes if OPS[relation](y,z) else no, x, y)
    return result


class PairedTests(unittest.TestCase):
    def test_counts_and_strategies(self):
        self.assertEqual(paired_sum(7, LEFT, ">", RIGHT, UNIT), 4)
        for strategy in ("auto", "reuse", "direct"):
            for verify in (False, True):
                fn = Accelerator(verify=verify, strategy=strategy).paired_sum
                self.assertEqual(fn(7, LEFT, ">", RIGHT, UNIT), 4)
                self.assertEqual(fn(7, LEFT, ">", RIGHT, UNIT, CUBE), 13)
                self.assertEqual(fn(0, LEFT, "<", RIGHT, UNIT, CUBE), 0)
                self.assertEqual(fn(1, (1,-1,3), "<", (1,0,4), CUBE), -1)

    def test_alternating_for_large_counts(self):
        fn = Accelerator(verify=True).paired_sum
        m = N//2
        for rel in OPS:
            yes = OPS[rel](0, -1)
            tie = OPS[rel](0, 0)
            self.assertEqual(fn(N, LEFT, rel, RIGHT, UNIT), (yes+tie)*m)
            self.assertEqual(fn(N, LEFT, rel, RIGHT, CUBE), (yes+tie)*(m*(m-1)//2)**2)
            self.assertEqual(fn(N-1, LEFT, rel, RIGHT, UNIT), (yes+tie)*m-tie)

    def test_strips_on_both_sides_of_a_tie(self):
        fn = Accelerator(verify=True).paired_sum
        p = (1,-3,2,-4,9,6,2,-3,-7,1)
        q = tuple(reversed(p))
        for left in ((0,-7,3), (5,13,11), (-19,-10,11), (4,-19,3)):
            a,b,d = left
            for delta in (-d-1,-d,1-d,-1,0,1,d-1,d,d+1):
                for step in (-1,0,1):
                    right = (3*a+step, 3*b+3*delta-20*step, 3*d)
                    for rel in OPS:
                        job = (41,left,rel,right,p,q)
                        self.assertEqual(fn(*job), simple(*job))

    def test_arbitrary_weights_and_divisors(self):
        rand = Random(101817)
        def line():
            d = rand.choice((1, 7, 13, N, rand.randrange(1,N)))
            return rand.randint(-d,d), rand.randint(-N,N), d
        for j in range(520):
            p = tuple(rand.randint(-10**6,10**6) for _ in range(10))
            q = rand.choice((tuple(-k for k in p), p, ZERO, UNIT))
            job = (rand.randrange(127), line(), rand.choice(tuple(OPS)), line(), p, q)
            self.assertEqual(paired_sum(*job), simple(*job))

    def test_last_step(self):
        fn = Accelerator(verify=True).paired_sum
        p = (10**6,-10**6)*5
        q = tuple(reversed(p))
        for left,right in (((-N, -N, 1), (-N, 0, 1)), ((1-N, 1, N), (-1, 1, 1)),
                           ((295764416920441, -1, 478544560574293), (2, 1, 3)),
                           ((N-1, -N, N), (N-2, -N, N-1))):
            x = N-1
            y = (left[0]*x + left[1])//left[2]
            z = (right[0]*x + right[1])//right[2]
            for relation in OPS:
                tail = left,relation,right,p,q
                self.assertEqual(fn(N,*tail)-fn(x,*tail), value(p if OPS[relation](y,z) else q, x, y))

    def test_invalid_inputs_even_for_empty_range(self):
        class I(int):
            pass

        class S(str):
            pass

        class T(tuple):
            pass

        line = [(), [], T(LEFT), list(LEFT), (1,1), (0,0,0), (0,0,-1), (N+1,0,1),
                (0,-N-1,1), (0,0,N+1), (1,True,1), (I(1),0,1), (1,0,1.0)]
        weights = [(), list(UNIT), T(UNIT), UNIT+(0,), UNIT[:-1]]
        for i in range(10):
            for bad in (True, I(1), 10**6+1, -10**6-1, 0.0):
                weights.append(UNIT[:i]+(bad,)+UNIT[i+1:])
        for i, invalid in enumerate(([-1,N+1,True,I(0),1.0], line, [None,S("=="),"=","≠"], line,
                                     weights, weights)):
            for bad in invalid:
                job = [0,LEFT,"<=",RIGHT,UNIT,ZERO]
                job[i] = bad
                for fn in (paired_sum, Accelerator(verify=True).paired_sum, Accelerator(strategy="direct").paired_sum):
                    with self.assertRaises((TypeError, ValueError)):
                        fn(*job)


if __name__ == "__main__":
    unittest.main()
