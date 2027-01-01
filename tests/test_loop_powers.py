"""Exact polynomial reductions with large shifts and bounded intermediate work."""
from math import comb
import unittest
from unittest.mock import patch

from speedups import _loop_powers
from speedups.accelerator import Accelerator
from speedups.formula import sum_formula
from speedups.loops import accelerate, loop_method


def squares(first, stop):
    return sum(i**2 for i in range(first,stop))


def descending(first, stop, step):
    cost = -17
    for i in range(first,stop,step):
        line = 3*i+7
        cost -= line**3
    return cost


def matrix(a, b, s, c, d, t):
    return sum((i**2+j**2)**3 for i in range(a,b,s) for j in range(c,d,t))


def weighted(n, scale):
    return sum(scale*i for i in range(n))


def high(n):
    return sum(((x**2)**3)**2 for x in range(n))


def over(n):
    return sum(x*((x**2)**3)**2 for x in range(n))


def huge_coefficient(n, a):
    return sum((a**3)**3 * (a**3)**3 * (a**3)**3 * (a**3)**3 * (a**3)**3 * x
               for x in range(n))


def biased(n, initial):
    answer = 3
    counter = initial
    for i in range(n,0,-1):
        counter += 2
        answer += (counter+i)**2
    return answer


def filtered(n):
    return sum((i**3)**2 for i in range(n) if i > 17)


def stepped(n, d):
    return sum((i**3)**2 // d for i in range(n))


def shifted_distance(a, b, s):
    return sum((a-i)**2 for i in range(a,b,s))


def zero_grid(n, width, step):
    amount = 19
    for i in range(n):
        for j in range(0,width,step):
            amount += (i**2+j**2)**3
    return amount


def literal_sum(n):
    return n*(n-1)*(2*n-1)//6


class PowerSums(unittest.TestCase):
    def setUp(self):
        self.engine = Accelerator(verify=True)

    def selected(self, f, args, expected):
        self.assertEqual(loop_method(f,*args),"powers")
        wrapped = accelerate(f)
        self.assertEqual(loop_method(wrapped,*args),"powers")
        self.assertEqual(wrapped(*args),expected)
        self.assertEqual(self.engine.run_loop(f,*args),expected)

    def test_large_origin(self):
        a, b = 10**12+37, 10**15
        self.selected(squares,(a,b),literal_sum(b)-literal_sum(a))
        self.selected(squares,(-b,-a),literal_sum(b+1)-literal_sum(a+1))
        self.assertEqual(loop_method(squares,0,1000),"rounded")
        self.assertEqual(loop_method(squares,a,a+384),"original")

    def test_legacy_orientation_has_priority(self):
        args = (10**12+3,10**12-3010, -1)
        self.assertEqual(loop_method(shifted_distance,*args),"rounded")
        self.assertEqual(self.engine.run_loop(shifted_distance,*args),literal_sum(3013))

    def test_reversed_steps_initial_values_and_ordered_counters(self):
        for f,args in ((descending,(10**11,10**11-2300,-4)),
                       (descending,(-10**11,-10**11+3100,6)),
                       (biased,(503,10**11))):
            self.selected(f,args,f(*args))

    def test_product_of_independent_signed_ranges(self):
        for rows,columns in ((21,21),(2,250),(487,1),(385,0)):
            a,c = 10**11,-10**13
            args = a,a-rows*3,-3,c,c+columns*2,2
            self.selected(matrix,args,matrix(*args))
        self.selected(zero_grid,(10**15,0,1),19)
        self.assertEqual(self.engine.run_loop(zero_grid,0,3,0),19)
        with self.assertRaises(ValueError):
            self.engine.run_loop(zero_grid,400,3,0)

    def test_degree_twelve_and_thirteen(self):
        n = 10**12+17
        # i**12 counts assignments to i labels. Group them by the number
        # of distinct labels and sum binomial coefficients over i.
        counts = [1]+[0]*12
        for _ in range(12):
            counts = [0]+[k*(counts[k]+counts[k-1]) for k in range(1,13)]
        want = sum(comb(n,k+1)*v for k,v in enumerate(counts))
        self.selected(high,(n,),want)
        self.assertEqual(loop_method(over,500),"original")
        self.assertEqual(self.engine.run_loop(over,500),over(500))

    def test_coefficient_limit_and_formula_boundary(self):
        self.selected(weighted,(1000,-10**15),-10**15*499500)
        with self.assertRaises(ValueError):
            sum_formula("sum(k*x for x in range(n))",{"n":1000,"k":10**15})
        self.assertEqual(loop_method(huge_coefficient,401,10**15),"original")
        self.assertEqual(self.engine.run_loop(huge_coefficient,401,10**15),
                         huge_coefficient(401,10**15))
        self.assertEqual(loop_method(weighted,500,10**15+1),"original")

    def test_nonpolynomial_cases_never_lose_a_filter_or_divisor(self):
        for f,args in ((filtered,(500,)),(stepped,(500,3)),(stepped,(500,-3))):
            self.assertEqual(loop_method(f,*args),"original")
            self.assertEqual(self.engine.run_loop(f,*args),f(*args))
        with self.assertRaises(ZeroDivisionError):
            self.engine.run_loop(stepped,500,0)

    def test_independent_check_detects_an_arithmetic_defect(self):
        with patch.object(_loop_powers,"_sums",return_value=[0]*13):
            with self.assertRaises(AssertionError):
                self.engine.run_loop(squares,10**9,10**9+401)

    def test_power_sum_recurrence_including_zero(self):
        for n in (0,1,2,5,17,100,385):
            self.assertEqual(_loop_powers._sums(n,12),
                             [sum(i**p for i in range(n)) for p in range(13)])


if __name__ == "__main__":
    unittest.main()
