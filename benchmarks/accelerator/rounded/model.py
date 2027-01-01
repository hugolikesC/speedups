"""Independent verification of exact rounded totals by interpolation on a triangular grid."""
from importlib.util import module_from_spec, spec_from_file_location
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
NAMES = ["D","G","R","V","AA","AE","AM","AN","AS","AY","BD","BH","BJ","BO","BP","BQ","BT","BU","BW","BY","CI","CJ","CO","CR"]
POWERS = tuple((degree - j, j) for degree in range(4) for j in range(degree + 1))
LIMIT = 10**15


def load(group, name):
    assert name in NAMES
    filename = {"applications": "workload", "transfer": "workload", "methods": "candidate",
                "stress": "stress", "specialists": "specialist", "forms": "workload"}[group]
    path = HERE / group / name / (filename + ".py")
    spec = spec_from_file_location(group + "_" + name, path)
    module = module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def validate(n, a, b, d, c):
    assert all(type(v) is int for v in (n, a, b, d))
    assert 0 <= n <= LIMIT and max(abs(a), abs(b), d) <= LIMIT and d > 0
    assert type(c) is tuple and len(c) == 10
    assert all(type(z) is int and abs(z) <= 10**6 for z in c)


def weight(x, y, c):
    return sum(z * x**i * y**j for z, (i, j) in zip(c, POWERS) if z)


def direct(n, a, b, d, c):
    return sum(weight(x, (a*x+b)//d, c) for x in range(n))


def _choose(x, i):
    # The interpolation grid can involve negative formal coordinates.
    if i == 0:
        return 1
    if i == 1:
        return x
    if i == 2:
        return x*(x-1)//2
    return x*(x-1)*(x-2)//6


def _interpolate(f):
    # Forward differences in two directions on x + y <= 3.
    table = {(x, y): f(x, y) for x, y in POWERS}
    return {(i, j): sum((-1)**(i+j-u-v) * comb(i, u) * comb(j, v) * table[u, v]
                         for v in range(j+1) for u in range(i+1))
            for i, j in POWERS}


def oracle(n, a, b, d, c):
    """Compute a cubic weight over a line by counting horizontal strips."""
    result, sign = 0, 1
    def f(x, y):
        return weight(x, y, c)
    while n:
        # Make the next denominator at most half as large. For a negative
        # residual, floor(-w/d) = -floor((w + d - 1)/d) on integer w.
        slope, r = divmod(a, d)
        direction = 1
        if 2*r > d:
            slope, r, b, direction = slope + 1, d - r, d - 1 - b, -1
        offset, rem = divmod(b, d)
        height = (r*(n-1)+rem)//d
        terms = _interpolate(lambda x, y: f(x, slope*x + direction*(y + offset)))
        # At the top of the rectangle the second binomial factor is
        # constant. The first factor sums to the next binomial.
        result += sign * sum(z * comb(n, i+1) * comb(height, j)
                             for (i, j), z in terms.items() if z)
        if not height:
            break
        strip = [(j-1, i+1, z) for (i, j), z in terms.items() if j and z]
        if not strip:
            break
        # Moving down one row takes a difference in y. Summing over
        # the columns before the first crossing adds one to the x order.
        def f(x, y, coefficients=strip):
            return sum(z * _choose(x, i) * _choose(y, j) for i, j, z in coefficients)
        sign = -sign
        n, a, b, d = height, d, d-rem+r-1, r
    return result
