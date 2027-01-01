"""Integer box totals, clipping, and exact edge comparisons."""
from random import Random
import unittest

from speedups.accelerator import Accelerator
from speedups.grid import grid_sum

N = 10**15
UNIT = (1,)+(0,)*9
XY = (0,)*4+(1,)+(0,)*5
C = (3,4,-7,8,-3,-2,-1,9,-9,6)


def simple(w,h,rules,c):
    result = 0
    for x in range(w):
        for y in range(h):
            if all(u*x+v*y <= limit for u,v,limit in rules):
                terms = (1,x,y,x*x,x*y,y*y,x**3,x*x*y,x*y*y,y**3)
                result += sum(a*b for a,b in zip(c,terms))
    return result


class GridTests(unittest.TestCase):
    def test_example_and_strategies(self):
        # Seven items fit. There are eight pairs of counts on the boundary.
        limits = ((1,1,7),)
        self.assertEqual(grid_sum(8,8,limits,UNIT),36)
        for strategy in ("auto","direct","reuse"):
            for verify in (False,True):
                fn = Accelerator(strategy=strategy,verify=verify).grid_sum
                self.assertEqual(fn(8,8,limits,UNIT),36)
                self.assertEqual(fn(8,8,limits,XY),126)
                self.assertEqual(fn(N,N,(),XY), (N*(N-1)//2)**2)
                self.assertEqual(fn(N,0,(),UNIT),0)
                self.assertEqual(fn(0,N,(),UNIT),0)
                self.assertEqual(fn(9,7,((0,0,-1),),C),0)

    def test_lines_and_huge_endpoints(self):
        fn = Accelerator(verify=True).grid_sum
        diagonal = ((1,-1,0),(-1,1,0))
        self.assertEqual(fn(N,N,diagonal,XY),N*(N-1)*(2*N-1)//6)
        self.assertEqual(fn(N,N,((1,1,N-1),),UNIT),N*(N+1)//2)
        self.assertEqual(fn(N,N,diagonal*24,UNIT),N)
        last = ((-N,0,N-N**2),(0,-N,N-N**2))
        self.assertEqual(fn(N,N,last,XY),(N-1)**2)
        self.assertEqual(fn(N,N,((-N,0,-N**2),),UNIT),0)
        for a in (1,2,N//2,N-1,N):
            exact = ((1,-a,0),(-1,a,0))
            self.assertEqual(fn(N,N,exact,UNIT), (N-1)//a+1)
        # An even left side cannot equal one.
        line = ((2,-N,1),(-2,N,-1))
        self.assertEqual(fn(N,N,line,UNIT),0)

    def test_floor_boundaries(self):
        fn = Accelerator(verify=True).grid_sum
        for step in (-7,-1,0,1,7):
            for den in (1,2,7,23,N):
                for shift in (-den-1,-1,0,1,den,den+1):
                    for gap in (-1,0,1,den-1,den):
                        rules = ((-step,den,shift+gap),(step,-den,-shift))
                        job = 21,9,rules,C
                        self.assertEqual(fn(*job),simple(*job))

    def test_signed_rules(self):
        rand = Random(51941)
        for i in range(420):
            w,h = rand.randrange(22),rand.randrange(24)
            x,y = rand.randrange(w or 1),rand.randrange(h or 1)
            rules = []
            for j in range(rand.randrange(15)):
                r = rand.choice((1,2,7,N))
                u,v = rand.randint(-r,r),rand.randint(-r,r)
                limit = u*x+v*y+rand.choice((-1,0,0,1,rand.randrange(60)))
                rules.append((u,v,limit))
            charge = tuple(rand.randint(-10**6,10**6) for _ in range(10))
            job = w,h,tuple(rules),charge
            self.assertEqual(grid_sum(*job),simple(*job))

    def test_negative_weights_and_exact_cancellation(self):
        fn = Accelerator(verify=True).grid_sum
        rule = ((1,1,N-1),)
        for i,j in ((1,2),(3,5),(6,9),(7,8)):
            weights = tuple((k==i)-(k==j) for k in range(10))
            self.assertEqual(fn(N,N,rule,weights),0)
        self.assertEqual(fn(N,N,(),(-10**6,)+(0,)*9),-N*N*10**6)

    def test_validate_even_for_empty_grids(self):
        class T(tuple):
            pass

        class I(int):
            pass

        bad_dims = [True,I(1),-1,N+1,1.0]
        bad_rules = [[],T(()),((1,1),),([1,1,0],),(T((0,1,2)),),((0,0,0),)*49]
        for i,limit in enumerate((N,N,N*N)):
            for v in (-limit-1,limit+1,I(1),True,1.0):
                rule = [0,0,0]
                rule[i] = v
                bad_rules.append((tuple(rule),))
        bad_weights = [T(C),list(C),C[:-1],C+(0,)]
        for i in range(10):
            for value in (-1000001,1000001,True,I(0),0.0):
                bad_weights.append(C[:i]+(value,)+C[i+1:])
        for i,values in enumerate((bad_dims,bad_dims,bad_rules,bad_weights)):
            for value in values:
                job = [0,0,(),UNIT]
                job[i] = value
                for fn in (grid_sum,Accelerator(verify=True).grid_sum,Accelerator(strategy="direct").grid_sum):
                    with self.assertRaises((TypeError,ValueError)):
                        fn(*job)


if __name__ == "__main__":
    unittest.main()
