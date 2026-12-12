"""Exact search lotteries with integer event ordering and common target scale."""
from __future__ import annotations

from fractions import Fraction
from heapq import heapify, heappop, heappush
from math import gcd

from fast import expected
from guarded import Guarded, _data, _expected
from order_only import _result
from weighted import Lottery, _bound, _deadlines

_ZERO = Fraction(0)
_ONE = Fraction(1)
_CAP = Fraction(11, 10)
_EMPTY = Lottery((), (), _ONE, (), (), (), (_ONE,), (), 1)


def _targets(p, limits, q):
    """Clip doubled midpoint caps, retaining integer prefix widths and areas."""
    caps = [2*t-q*w for w, t in zip(p, limits)]
    base = tuple(sorted(range(len(p)), key=caps.__getitem__))
    total = remaining = sum(p)
    area = q*total*total
    for split, i in enumerate(base):
        if caps[i]*remaining >= area:
            break
        area -= p[i]*caps[i]
        remaining -= p[i]
    else:
        raise ArithmeticError("insufficient area under completion caps")

    # The suffix shares one clipped height. Use a common denominator only
    # for the height and area calculations, reducing the extra factor once.
    common = gcd(area, remaining)
    factor = remaining//common
    scale = q*factor
    ceiling = area//common
    means = [None]*len(p)
    widths, areas = [0], [0]
    heights, ends = [], []
    x = s = 0
    for j, i in enumerate(base[:split]):
        means[i] = Fraction(limits[i], q)
        x += p[i]
        c = caps[i]
        s += p[i]*c
        if c != caps[base[j+1]]:
            widths.append(x)
            areas.append(s*factor)
            heights.append(c*factor)
            ends.append(j)
    # No earlier cap can equal the first clipped cap. Once an unsaturated
    # cap is removed the remaining mean strictly increases.
    twice = 2*scale
    for i in base[split:]:
        means[i] = Fraction(ceiling + scale*p[i], twice)
    widths.append(total)
    areas.append(scale*total*total)
    heights.append(ceiling)
    return base, tuple(means), widths, areas, heights, ends, scale


def _events(n, x, s, heights, ends, scale):
    """Return the exact level and cut tables. x and s include both endpoints."""
    groups = len(heights)
    levels = [_ZERO] if groups < n else []
    cut = [1]*(n-1)
    left = list(range(-1, groups))
    right = list(range(1, groups+2))
    # All candidate times after multiplication by scale are fractions
    # with denominator at most total_width**3. This grid separates them.
    bits = 6*x[-1].bit_length()
    queue = []
    for j in range(1, groups):
        num = heights[j] - heights[j-1]
        den = x[j+1] - x[j-1]
        if num < scale*den:
            queue.append(((num << bits)//den, j, num, den))
    heapify(queue)

    last = -1
    while queue:
        key, j, num, den = heappop(queue)
        a = left[j]
        if a < 0:  # retired boundary, leftover prediction
            continue
        b = right[j]
        if key != last:
            levels.append(Fraction(num, scale*den))
            last = key
        cut[ends[j-1]] = len(levels)
        left[j] = -1
        left[b] = a
        right[a] = b
        # Neighbor forecasts only move earlier. Their first pop therefore
        # has the current time even when older entries remain in the heap.
        for k in (a, b):
            if not 0 < k < groups:
                continue
            l, r = left[k], right[k]
            u, v = x[k]-x[l], x[r]-x[k]
            num = u*(s[r]-s[k]) - v*(s[k]-s[l])
            den = u*v*(u+v)
            if num < scale*den:
                heappush(queue, ((num << bits)//den, k, num, den))

    levels.append(_ONE)
    for j in range(1, groups):
        if left[j] >= 0:
            if s[j] != scale*x[j]*x[j]:
                raise ArithmeticError("residual gap at end of mixture")
            cut[ends[j-1]] = len(levels)
    return tuple(levels), tuple(cut)


def from_scaled(p, d, ratio, witness, limits, q):
    """Internal constructor for feasible positive-integer scaled completion caps.

    p, d and witness are already validated tuples. Block i has an expected
    completion upper bound of limits[i]/q. The supplied metadata is retained.
    """
    if not p:
        return _EMPTY
    base, means, x, s, heights, ends, scale = _targets(p, limits, q)
    levels, cut = _events(len(p), x, s, heights, ends, scale)
    grid = max(t.denominator for t in levels)**2
    return Lottery(p, d, ratio, witness, means, base, levels, cut, grid)


def _protect(costs, orders, cap, solver):
    p, fav, f, d, cap = _data(costs, orders, cap)
    if not p:
        return Guarded(cap, (), (), _ONE, (), _EMPTY, 0)
    ranked = tuple(sorted(range(len(p)), key=d.__getitem__))
    fixed, order = _result(p, fav, f, ranked, d, cap)
    ratio, witness, passes = solver(p, fav, f, ranked, d, cap)
    a = cap.numerator*ratio.denominator
    b = cap.denominator*ratio.numerator
    q = cap.denominator*ratio.denominator
    limits = [min(a*x, b*y) for x, y in zip(f, d)]
    lottery = from_scaled(p, d, ratio, witness, limits, q)
    return Guarded(cap, f, d, fixed, order, lottery, passes)


def protect_integer(costs, orders, cap=_CAP):
    """Full binary-scan planner, preserving planners.protect_fast's metadata."""
    return _protect(costs, orders, cap, expected)


def protect_jump_integer(costs, orders, cap=_CAP):
    """Full jump-scan planner, preserving guarded.protect's metadata."""
    return _protect(costs, orders, cap, _expected)


def solve_integer(costs, priorities=(), *, include_ascending=True):
    """Unguarded counterpart of weighted.solve, including partial priorities."""
    p = tuple(costs)
    if any(type(w) is not int or w <= 0 for w in p):
        raise ValueError("costs must be positive integers")
    if type(include_ascending) is not bool:
        raise TypeError("include_ascending must be a bool")
    d = _deadlines(p, priorities, include_ascending)
    if not p:
        return _EMPTY
    ratio, witness = _bound(p, d)
    limits = [ratio.numerator*t for t in d]
    return from_scaled(p, d, ratio, witness, limits, ratio.denominator)
