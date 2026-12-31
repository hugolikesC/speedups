"""Eight exact sums over five nested affine ranges."""

from itertools import combinations
from math import comb


def _positions():
    return tuple(("var", i) for i in range(5))


def _product(first, *rest):
    value = first
    for other in rest:
        value = ("*", value, other)
    return value


def _strict_tail(n):
    bounds = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    m = ("var", 4)
    expr = _product(m, ("-", m, 1), ("-", m, 2), ("-", m, 3), ("-", m, 4))
    # The five ordered choices below m turn the descending chain into
    # a ten-element subset, with 5! orders for the five extra elements.
    return "strict-tail", bounds, expr, 120 * comb(n, 10)


def _weak_gaps(n):
    bounds = ((n,), (1, 1), (1, 0, 1), (1, 0, 0, 1), (1, 0, 0, 0, 1))
    i, j, k, l, m = _positions()
    gap = ("-", i, j)
    term = _product(-1000000, gap, ("-", gap, 1), ("-", k, l), ("-", l, m), m)
    expr = ("+", term, ("*", 17, ("-", i, k)))
    # The six gaps from n-1 down to zero sum to n-1. Weighting a gap
    # by its r-th falling factorial replaces 1/(1-z) by r! z^r/(1-z)^(r+1).
    # The first term uses orders 2,1,1,1. The second spans two single gaps.
    answer = -2000000 * comb(n + 4, 10) + 34 * comb(n + 4, 6)
    return "weak-gaps", bounds, expr, answer


def _odd_growth(n):
    bounds = ((n,), (1, 2), (1, 0, 2), (1, 0, 0, 2), (1, 0, 0, 0, 2))
    expr = ("+", ("*", 2, ("var", 4)), 1)
    # In terms of the next odd stop t, summing the four inner levels
    # gives t^2, (4t^3-t)/3, (8t^4-5t^2)/3, (384t^5-420t^3+81t)/45.
    # Sum that last polynomial over t = 1, 3, ..., 2n-1.
    square = n * n
    answer = square * (2048 * square * square - 3400 * square + 1397) // 45
    return "odd-growth", bounds, expr, answer


def _mirrored_fan(n):
    bounds = ((n,), (1, 2), (0, 1, 2), (1, 1, 2, 2), (1, 1, 2, 3, 8))
    i, j, k, l, m = _positions()
    last = ("+", ("+", i, ("*", 2, j)), ("+", ("*", 3, k), ("*", 8, l)))
    delta = ("-", ("*", 2, m), last)
    expr = _product(delta, delta, delta, ("-", i, j), ("-", k, l))
    # Each m pairs with last-m. Their cubic terms cancel, including
    # the zero contribution of any fixed point of the reflection.
    return "mirrored-fan", bounds, expr, 0


def _late_staircase(n):
    bounds = ((3,), (1, 1), (n, 2, 1), (1, 0, 0, 1), (0, 0, 0, 0, 1))
    i, j, k, l, m = _positions()
    factor = ("-", ("-", ("*", 3, i), ("*", 2, j)), 4)
    expr = _product(factor, ("-", k, l), ("-", ("-", l, m), 1), m, ("-", m, 1))
    # For width w the four gaps w-1-k, k-l, l-m-1, m sum to w-2.
    # Falling factorials of orders 0,1,1,2 give 2 C(w+1,7).
    answer = sum((3 * a - 2 * b - 4) * 2 * comb(n + 2 * a + b + 1, 7)
                 for a in range(3) for b in range(a + 1))
    return "late-staircase", bounds, expr, answer


def _fifths(t):
    return t * t * (t + 1) ** 2 * (2 * t * t + 2 * t - 1) // 12


def _offset_fifth(n):
    bounds = ((6,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (n, 8, 7, 5, 3))
    i, j, k, l, m = _positions()
    shifted = ("-", m, ("+", ("+", i, j), ("+", k, l)))
    expr = _product(shifted, shifted, shifted, shifted, shifted)
    # The four outer indices are exactly the 15 four-subsets in reverse.
    # Split the shifted fifth powers at zero to account for the negative tail.
    answer = 0
    for d, c, b, a in combinations(range(6), 4):
        offset = a + b + c + d
        stop = n + 8 * a + 7 * b + 5 * c + 3 * d
        answer += _fifths(stop - 1 - offset) - _fifths(offset)
    return "offset-fifth", bounds, expr, answer


def _empty_tip(n):
    bounds = ((n,), (1, 0), (0, 8, 0), (1, 0, 8, 0), (0, 0, 0, 0, 8))
    i, _, _, _, m = _positions()
    expr = ("*", ("+", i, 1), ("+", m, 1))
    # j and hence l can only be zero. The innermost range is always empty.
    return "empty-tip", bounds, expr, 0


def _long_product():
    bounds = ((3,), (0, 2), (1, 0, 1), (2, 1, 0, 1), (0, 0, 1, 1, 2))
    # Five variables, eight two-leaf factors and eleven single factors
    # use exactly 63 nodes and 24 levels, counting leaves.
    expr = _product(*_positions(), *(("+", 1000000, 999999) for _ in range(8)),
                    *([-1000000] * 11))
    # Drop the zero prefixes and use the triangular number for the last loop.
    weight = 0
    for a in (1, 2):
        for b in range(1, 2 * a):
            for c in range(1, b + 1):
                for d in range(1, 2 + a + c):
                    stop = b + c + 2 * d
                    weight += a * b * c * d * (stop * (stop - 1) // 2)
    answer = weight * 1999999**8 * (-1000000)**11
    return "long-product", bounds, expr, answer


def cases():
    return (
        _strict_tail(10**15),
        _weak_gaps(10**12 + 39),
        _odd_growth(10**13 + 117),
        _mirrored_fan(10**15 - 1),
        _late_staircase(10**15 - 123),
        _offset_fifth(10**15),
        _empty_tip(10**14 + 3),
        _long_product(),
    )
