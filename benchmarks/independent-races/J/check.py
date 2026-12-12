"""Independent rational checks and optional isolated procedure measurements."""
import argparse
from fractions import Fraction
from itertools import product
from math import isqrt, prod
from random import Random
from statistics import median
from time import process_time_ns
from types import GeneratorType

from fixtures import _bareiss, _direct, _inputs, _modular, cases


def reference(matrix):
    """Rational row reduction with normalized pivots, independent of Bareiss."""
    a = [list(map(Fraction, row)) for row in matrix]
    for k in range(len(a)):
        i = next((i for i in range(k, len(a)) if a[i][k]), None)
        if i is None:
            return False
        a[k], a[i] = a[i], a[k]
        a[k] = [v / a[k][k] for v in a[k]]
        for i in range(k+1, len(a)):
            coef = a[i][k]
            a[i] = [v-coef*w for v,w in zip(a[i], a[k])]
    return True


def drain(g):
    assert type(g) is GeneratorType
    count = 0
    while True:
        try:
            item = next(g)
        except StopIteration as end:
            return end.value, count
        if item is not None:
            raise AssertionError("unexpected yielded value")
        count += 1


def examples(quick):
    yield ((0,),)
    yield ((-1,),)
    yield ((0, 1), (1, 0))
    yield ((1, 2), (2, 4))
    yield ((1, 2, 0), (2, 4, 1), (3, 6, 5))
    yield ((-2, 1, 0), (0, 0, 1), (1, 2, 3))
    # A zero elimination multiplier still needs a scaling by 2.
    yield ((2, 0, 1), (0, 1, 0), (1, 1, 1))
    # Independently sieve the prime interval. On diagonal matrices a
    # failed reduction at exact equality in the norm bound cannot decide.
    sieve = [True]*32768
    for p in range(2, isqrt(32767)+1):
        if sieve[p]:
            for i in range(p*p, 32768, p):
                sieve[i] = False
    ps = [p for p in range(32767, 30000, -1) if sieve[p]]
    assert len(ps) >= 37 and ps[0] == 32749
    for n in (1, 2, len(ps)):
        yield ((prod(ps[:n]), 0), (0, 1))

    rng = Random(6457)
    for _ in range(12 if quick else 120):
        n = rng.randint(2, 8)
        rows = [tuple(rng.randint(-7, 7) for _ in range(n)) for _ in range(n)]
        if n > 2 and rng.randrange(3) == 0:
            rows[-1] = tuple(x-2*y for x,y in zip(rows[0], rows[1]))
        yield tuple(rows)


def exhaustive():
    """All ternary 3 by 3 matrices, with the determinant expanded explicitly."""
    for a,b,c,d,e,f,g,h,i in product((-1, 0, 1), repeat=9):
        matrix = ((a,b,c), (d,e,f), (g,h,i))
        det = a*(e*i-f*h) - b*(d*i-f*g) + c*(d*h-e*g)
        answer = det != 0
        assert _direct(matrix) is answer
        assert drain(_bareiss(matrix))[0] is answer
        assert drain(_modular(matrix))[0] is answer


def verify(seed):
    inputs = dict(_inputs(seed))
    tasks = list(cases(seed))
    assert len(inputs) == len(tasks) == 3
    assert [t[0] for t in tasks] == list(inputs)
    for name, direct, factories in tasks:
        answer = reference(inputs[name])
        assert answer is (name != "j-linked")
        assert direct() is answer
        assert type(factories) is dict and list(factories) == ["bareiss", "modular"]
        for make in factories.values():
            a, b = make(), make()
            assert a is not b
            for _ in range(3):
                assert next(a) is None
            value, count = drain(b)
            assert value is answer and count >= 3
            a.close()
            assert drain(make()) == (answer, count)
        assert direct() is answer


def time_one(fn):
    start = process_time_ns()
    fn()
    return process_time_ns()-start


def measurements():
    print("Median CPU microseconds for each isolated method over seven calls")
    for name, direct, factories in cases(903):
        methods = {"direct": direct}
        for label, make in factories.items():
            methods[label] = lambda make=make: drain(make())
        samples = {label: [] for label in methods}
        order = list(methods)
        for _ in range(7):
            for label in order:
                samples[label].append(time_one(methods[label]))
            order = order[1:] + order[:1]
        print(name, *(f"{k}={median(v)/1000:.1f}" for k,v in samples.items()))


def main():
    if not __debug__:
        raise RuntimeError("run without -O to enable all checks")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="smaller test sample")
    parser.add_argument("--time", action="store_true", help="also measure separate methods")
    args = parser.parse_args()
    for count, matrix in enumerate(examples(args.quick), 1):
        expected = reference(matrix)
        assert _direct(matrix) is expected
        for method in (_bareiss, _modular):
            assert drain(method(matrix))[0] is expected
    seeds = (903,) if args.quick else (903, 7, -371, 2**80+1, 682)
    for seed in seeds:
        verify(seed)
    print(f"Passed {count} additional matrices and {3*len(seeds)} fixture requests")
    if not args.quick:
        exhaustive()
        print("All 19,683 ternary 3 by 3 matrices matched the expanded determinant")
    if args.time:
        measurements()


if __name__ == "__main__":
    main()
