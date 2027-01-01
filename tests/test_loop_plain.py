"""The order of arithmetic checks must leave old choices available."""
from unittest.mock import patch
import unittest

from speedups import _loop_powers, formula
from speedups.accelerator import Accelerator
from speedups.loops import accelerate, loop_method


def offset_cost(start,stop):
    return sum(i*i for i in range(start,stop))


def area(left,right,top,bottom):
    count = 7
    for row in range(top,bottom):
        for col in range(left,right):
            count += row*(col+1)
    return count


def counter(n, price):
    return sum(price * (i+1) for i in range(n))


def discount(n, price):
    return sum(price * i - (price-1) * i for i in range(n))


def reverse_far(a,b,s):
    return sum(i**2 for i in range(a,b,s))


def reverse(a,b,s):
    return sum((a-i)**2 for i in range(a,b,s))


def reverse_both(a,b,c,d):
    return sum((a-i)**3 + (c-j)**3 for i in range(a,b,-1) for j in range(c,d,-1))


def special(n, price):
    return sum(price*i for i in range(n) if i < 20)


def halved(n, price):
    return sum(price*(i//2) for i in range(n))


def too_high(n, price):
    return sum(price * i * ((i**3)**2)**2 for i in range(n))


class PlainSums(unittest.TestCase):
    def setUp(self):
        self.engine = Accelerator(verify=True)

    def test_distant_examples_skip_formula_parsing(self):
        start = 10**10
        with patch.object(formula,"_read",side_effect=AssertionError("general reader")):
            for f,args in ((offset_cost,(start,start+500)),(counter,(1000,-start)),
                           (area,(start,start+25,1,23)),(reverse_far,(start,start-4300,-2))):
                self.assertEqual(loop_method(f,*args),"powers")
                self.assertEqual(self.engine.run_loop(f,*args),f(*args))
                self.assertEqual(accelerate(f)(*args),f(*args))

    def test_small_weights_and_large_sizes_keep_old_choice(self):
        with patch.object(_loop_powers,"direct",side_effect=AssertionError("early power check")):
            self.assertEqual(loop_method(offset_cost,0,10**15),"rounded")
            self.assertEqual(loop_method(counter,10**14,10**6),"rounded")
            self.assertEqual(loop_method(area,0,10**14,1,20),"grid")
            self.assertEqual(loop_method(offset_cost,10**10,10**10+8),"original")
        self.assertEqual(loop_method(counter,1000,10**6+1),"powers")

    def test_cancellation_needs_the_general_reader(self):
        args = 1500,10**13
        with patch.object(formula,"_read",wraps=formula._read) as read:
            self.assertEqual(loop_method(discount,*args),"rounded")
            self.assertTrue(read.called)
        self.assertEqual(self.engine.run_loop(discount,*args),1500*1499//2)

    def test_other_orientations_can_have_small_coefficients(self):
        a,c = 10**10,10**11
        for f,args,method in ((reverse,(a,a-2100,-1),"rounded"),
                              (reverse_both,(a,a-170,c,c-190),"grid")):
            self.assertEqual(loop_method(f,*args),method)
            self.assertEqual(self.engine.run_loop(f,*args),f(*args))

    def test_rounding_and_filters_do_not_enter_the_early_path(self):
        with patch.object(_loop_powers,"direct",side_effect=AssertionError("early power check")):
            for f in (special,halved):
                self.assertNotEqual(loop_method(f,500,10**10),"powers")
                self.assertEqual(self.engine.run_loop(f,500,10**10),f(500,10**10))

    def test_bounded_expansion_can_decline(self):
        self.assertEqual(loop_method(too_high,500,10**10),"original")
        self.assertEqual(self.engine.run_loop(too_high,500,10**10),too_high(500,10**10))


if __name__ == "__main__":
    unittest.main()
