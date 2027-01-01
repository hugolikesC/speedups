"""A small-call decision may only select the user's own implementation."""
import unittest
from unittest.mock import patch

from speedups import _loop_plan, loops
from speedups.accelerator import Accelerator


def triangular(n):
    amount = 0
    for i in range(n):
        amount += i
    return amount


def tickets(n, /, fee=4):
    return sum(i+fee for i in range(n))


def default_stop(start, stop=600):
    return sum(i for i in range(start,stop))


def named_stop(start, *, stop=600):
    return sum(i for i in range(start,stop))


def fixed(width):
    total = 0
    for i in range(width):
        for j in range(250):
            total += i+j
    return total


def generator(n):
    return sum(i+j for i in range(n) for j in range(250))


def crosses_zero(n):
    return sum(i for i in range(n,255))


def stride(start, stop, step):
    return sum(i for i in range(start,stop,step))


def bill(n, price):
    return sum(price*i for i in range(n))


class ShortCalls(unittest.TestCase):
    def setUp(self):
        self.engine = Accelerator(verify=True)

    @unittest.skipIf(loops._FOR is None, "unknown instruction layout uses the full reader")
    def test_early_calls_never_read_source(self):
        with patch.object(_loop_plan,"_syntax",side_effect=AssertionError("read source")):
            self.assertEqual(self.engine.run_loop(triangular,384), 384*383//2)
            self.assertEqual(self.engine.run_loop(tickets,8,fee=3), 52)
            self.assertEqual(self.engine.run_loop(tickets,8), 60)
            with self.assertRaises(TypeError):
                self.engine.run_loop(tickets,n=8)
            with self.assertRaises(ValueError):
                self.engine.run_loop(stride,0,4,0)

    def test_first_eligible_size_and_reusable_decorator(self):
        with patch.object(_loop_plan,"_syntax",wraps=_loop_plan._syntax) as read:
            self.assertEqual(self.engine.run_loop(triangular,385), 385*384//2)
            self.assertEqual(read.call_count,1)
            wrapped = loops.accelerate(triangular)
            self.assertEqual(read.call_count,2)
            self.assertEqual(wrapped(8),28)
            self.assertEqual(wrapped(385),385*384//2)
            self.assertEqual(read.call_count,2)

    def test_hidden_constants_and_multiple_axes(self):
        for f, args in ((fixed,(2,)),(generator,(2,)),(crosses_zero,(-255,)),
                        (stride,(255,-255,-1)),(bill,(500,10**6))):
            with self.subTest(fn=f.__name__):
                self.assertFalse(loops._short(f,args,{}))
                self.assertNotEqual(loops.loop_method(f,*args),"original")
                self.assertEqual(self.engine.run_loop(f,*args),f(*args))

    def test_defaults_and_named_arguments_can_hide_a_long_range(self):
        for f, args, kwargs in ((default_stop,(1,),{}),(named_stop,(1,),{}),
                                (named_stop,(),{"start":0,"stop":550})):
            with self.subTest(fn=f.__name__):
                self.assertFalse(loops._short(f,args,kwargs))
                self.assertNotEqual(loops.loop_method(f,*args,**kwargs),"original")
                self.assertEqual(self.engine.run_loop(f,*args,**kwargs),f(*args,**kwargs))

    def test_changing_defaults_are_observed(self):
        original = default_stop.__defaults__
        try:
            default_stop.__defaults__ = (10,)
            self.assertEqual(self.engine.run_loop(default_stop,0),45)
        finally:
            default_stop.__defaults__ = original
        self.assertFalse(loops._short(default_stop,(0,),{}))
        self.assertEqual(self.engine.run_loop(default_stop,0),600*599//2)

    def test_unknown_instruction_layout_costs_only_an_extra_check(self):
        with patch.object(loops,"_FOR",None), patch.object(
                _loop_plan,"_syntax",wraps=_loop_plan._syntax) as read:
            self.assertFalse(loops._short(triangular,(5,),{}))
            self.assertEqual(self.engine.run_loop(triangular,5),10)
            self.assertEqual(read.call_count,1)

    def test_custom_objects_are_not_compared_and_execute_once(self):
        events = []

        class Count:
            def __index__(self):
                events.append("index")
                return 4

            def __lt__(self, other):
                raise AssertionError("preflight compared a custom object")

            __gt__ = __lt__

        n = Count()
        self.assertFalse(loops._short(triangular,(n,),{}))
        self.assertEqual(self.engine.run_loop(triangular,n),6)
        self.assertEqual(events,["index"])

    def test_outsized_and_noninteger_inputs(self):
        for n in (-10**80, True, 3.0, None):
            self.assertFalse(loops._short(triangular,(n,),{}))
        self.assertEqual(self.engine.run_loop(triangular,-10**80),0)
        with self.assertRaises(TypeError):
            self.engine.run_loop(triangular,3.0)


if __name__ == "__main__":
    unittest.main()
