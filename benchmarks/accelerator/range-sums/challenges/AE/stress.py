"""Eight exact signed sums over nested affine ranges."""

from math import comb


def _product(*terms):
    if len(terms) == 1:
        return terms[0]
    mid = len(terms) // 2
    return "*", _product(*terms[:mid]), _product(*terms[mid:])


def _power(term, exponent):
    return _product(*((term,) * exponent))


def cases():
    x, y, z, w, v = (("var", i) for i in range(5))
    million = 1_000_000

    # Values start at 1, then zero, then negative ninth powers.
    n = 10**15
    u = (n - 2) * (n - 1)
    ninths = u**2 * (2 * u**3 - 5 * u**2 + 6 * u - 3) // 20
    shoulder = ("ninth", ((n,),), _power(("-", 1, x), 9), 1 - ninths)

    # The two outer slices cancel through y = m-1. The extra point on
    # the negative slice contributes precisely -(1 + 0**7).
    m = million * million
    sign = ("-", 1, ("*", 2, x))
    distance = ("-", ("*", million, million), y)
    edge = ("lastcell", ((2,), (m, 1)),
            ("*", sign, ("+", 1, _power(distance, 7))), -1)

    # Exchange x and y. Only the product of the two negative factors survives.
    q = 10**12 + 39
    odd = ("*", _power(("-", x, y), 7), ("+", ("+", x, y), 3))
    gain = ("*", ("*", -2, x), ("*", -3, y))
    square = ("transpose", ((q,), (q, 0)), ("+", odd, gain),
              6 * (q * (q - 1) // 2)**2)

    # Four nonnegative gaps a have weights a, the last index v has
    # weight v+1 and the unused outer margin has weight one. Their
    # generating functions multiply to t**4 / (1-t)**11, at index size-1.
    size = 10**14 + 7
    bounds = ((size,), (1, 1), (1, 0, 1), (1, 0, 0, 1), (1, 0, 0, 0, 1))
    gaps = _product(("-", y, x), ("-", z, y), ("-", w, z),
                    ("-", v, w), ("-", -1, v))
    staircase = ("fivegaps", bounds, gaps, -comb(size + 5, 10))

    # For M = 8x+3y the interior terms at z and M-z cancel. The endpoint
    # contributes -M**3, including a zero contribution for an empty range.
    span = ("+", ("*", 8, x), ("*", 3, y))
    cubes = _power(("-", ("*", 2, z), span), 3)
    endpoint = ("unpaired", ((4,), (1, 1), (0, 8, 3)), cubes,
                -sum(k**3 for k in (8, 11, 16, 19, 22, 24, 27, 30, 33)))

    # The only reachable y is zero, so 8y never admits an inner point.
    empty = ("empty", ((2,), (0, 1), (0, 0, 8)), -million, 0)

    # Reflect z around (2x+3y)/2 for each fixed x, y and w.
    middle = ("-", ("*", 2, z), ("+", ("*", 2, x), ("*", 3, y)))
    factors = _product(_power(middle, 3), ("-", ("+", 1, x), ("*", 2, y)),
                       ("-", w, 2))
    balanced = ("mirror", ((4,), (2, 1), (1, 2, 3), (3, 0, 0, 0)), factors, 0)

    # For x from 0 to 4, the squared distances to y = 0..x+1
    # have row totals 1, 2, 6, 15 and 31.
    wide = ("widegain", ((5,), (2, 1)),
            _product(_power(-million, 4), _power(("-", x, y), 2)), 55 * 10**24)

    return shoulder, edge, square, staircase, endpoint, empty, balanced, wide
