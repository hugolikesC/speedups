"""Exact weighted search under several order-relative or per-job limits."""

from dataclasses import dataclass
from fractions import Fraction
from functools import cmp_to_key
from heapq import merge
from itertools import islice
from math import lcm
from pathlib import Path
import sys

parent = Path(__file__).resolve().parents[1]
if (parent / "weighted.py").is_file():
    sys.path.insert(0, str(parent))
from weighted import Lottery, _assemble, _targets


@dataclass(frozen=True)
class Infeasible:
    """A violating prefix, with required work strictly greater than allowed."""
    prefix: tuple[int, ...]
    required: int
    allowed: Fraction


@dataclass(frozen=True)
class Fixed:
    ratio: Fraction
    order: tuple[int, ...]


@dataclass(frozen=True)
class Plan:
    costs: tuple[int, ...]
    best: tuple[int, ...]
    limits: tuple[Fraction, ...]
    fixed: Fixed | Infeasible
    lottery: Lottery | Infeasible
    scans: int


def _number(value, minimum):
    if type(value) not in (int, Fraction) or value < minimum:
        raise ValueError(f"Use an integer or Fraction of at least {minimum}, or None")
    return Fraction(value)


def _prepare(costs, orders, caps, limits):
    p = tuple(costs)
    if any(type(w) is not int or w <= 0 for w in p):
        raise ValueError("Job costs must be positive integers")
    n, total = len(p), sum(p)
    d = [total] * n
    bounds = [Fraction(total)] * n
    if limits is not None:
        for i, limit in zip(range(n), limits, strict=True):
            if limit is not None:
                bounds[i] = min(bounds[i], _number(limit, 0))
    pairs = ((o, None) for o in orders) if caps is None else zip(orders, caps, strict=True)
    supplied = False
    for order, alpha in pairs:
        supplied = True
        if alpha is not None:
            alpha = _number(alpha, 1)
        seen = bytearray(n)
        work = 0
        for i in order:
            if type(i) is not int or not 0 <= i < n or seen[i]:
                raise ValueError("Supply complete permutations of job IDs")
            seen[i] = 1
            work += p[i]
            d[i] = min(d[i], work)
            if alpha is not None:
                bounds[i] = min(bounds[i], alpha * work)
        if work != total:
            raise ValueError("An order omits jobs")
    if not supplied:
        raise ValueError("Supply at least one order")
    return p, tuple(d), tuple(bounds)


def _failures(p, limits, q, by_limit):
    """Each limits[i] is the absolute cap multiplied by q."""
    w = g = allowed = 0
    fixed = None
    for length, i in enumerate(by_limit, 1):
        w += p[i]
        g += p[i] * w
        allowed += p[i] * limits[i]
        if q*w > limits[i] and fixed is None:
            fixed = Infeasible(tuple(by_limit[:length]), w, Fraction(limits[i], q))
        if q*g > allowed:
            return fixed, Infeasible(tuple(by_limit[:length]), g, Fraction(allowed, q))
    return fixed, None


def _merge(limits, d, by_limit, by_best, s, t):
    """Effective deadlines scaled by q*t, for candidate ratio s/(q*t)."""
    left = ((t*limits[i], i) for i in by_limit if t*limits[i] < s*d[i])
    right = ((s*d[i], i) for i in by_best if t*limits[i] >= s*d[i])
    return merge(left, right)


def _fixed(p, d, limits, q, by_limit, by_best):
    # Scan both prefixes backwards. A failed candidate on the left can
    # never become necessary again as the right prefix gets smaller.
    present = bytearray([2]) * len(p)
    weight, end = sum(p), len(p)
    top, bottom = 0, 1
    for j in reversed(by_best):
        while end and q*weight <= limits[by_limit[end-1]]:
            end -= 1
            i = by_limit[end]
            present[i] -= 1
            if not present[i]:
                weight -= p[i]
        if weight*bottom > top*d[j]:
            top, bottom = weight, d[j]
        present[j] -= 1
        if not present[j]:
            weight -= p[j]
    order = tuple(i for _, i in _merge(limits, d, by_limit, by_best, q*top, bottom))
    return Fixed(Fraction(top, bottom), order)


def _feasible(p, d, limits, q, by_limit, by_best, s, t):
    w = gap = 0
    for due, i in _merge(limits, d, by_limit, by_best, s, t):
        w += p[i]
        gap += p[i] * (q*t*w - due)
        if gap > 0:
            return False
    return True


def _hull(p, limits, q, left):
    """Upper envelope of increasing-slope lines, one per retained prefix."""
    hull = [(0, 0, 0)]
    weight = bias = 0
    for length, i in enumerate(left, 1):
        weight += p[i]
        bias += p[i] * (q*weight - limits[i])
        slope = q*weight
        while len(hull) >= 2:
            x, u, _ = hull[-2]
            y, v, _ = hull[-1]
            # Keep the middle line only if its two intersections are in order.
            if (u-v)*(slope-y) < (v-bias)*(y-x):
                break
            hull.pop()
        hull.append((slope, bias, length))
    return hull


def _expected(p, d, limits, q, by_limit, by_best):
    def compare(i, j):
        return limits[i]*d[j] - limits[j]*d[i]

    points = []
    for i in sorted(by_limit, key=cmp_to_key(compare)):
        if not points or compare(points[-1], i):
            points.append(i)
    lo, hi, scans = -1, len(points)-1, 0
    while hi-lo > 1:
        mid = (lo+hi)//2
        k = points[mid]
        scans += 1
        if _feasible(p, d, limits, q, by_limit, by_best, limits[k], d[k]):
            hi = mid
        else:
            lo = mid

    # At the optimum, a tie must remain eligible for the best-order side.
    k = points[hi]
    left = [i for i in by_limit if compare(i, k) < 0]
    right = [i for i in by_best if compare(i, k) >= 0]
    hull = _hull(p, limits, q, left)
    w = g = divisor = index = 0
    top, bottom, length = 0, 1, 0
    for count, j in enumerate(right, 1):
        w += p[j]
        g += w*p[j]
        divisor += d[j]*p[j]
        while index + 1 < len(hull):
            x, u, _ = hull[index]
            y, v, _ = hull[index+1]
            if x*w + u > y*w + v:
                break
            index += 1
        slope, bias, take = hull[index]
        value = q*g + slope*w + bias
        if value*bottom > top*divisor:
            top, bottom, length = value, divisor, count+take

    # The selected union is a tight prefix of the effective deadline order.
    merged = _merge(limits, d, by_limit, by_best, top, bottom)
    witness = tuple(i for _, i in islice(merged, length))
    beta = Fraction(top, q*bottom)
    scaled = tuple(min(bottom*limit, top*di) for limit, di in zip(limits, d))
    base, y = _targets(p, scaled, Fraction(1, q*bottom))
    return _assemble(p, d, beta, witness, base, y), scans+1


def protect(costs, orders, caps=None, *, limits=None):
    """Minimize work relative to the fastest supplied order under several caps.

    Supply positive integer costs and complete orders, each with every job ID.
    Optional caps correspond to orders, optional absolute limits to job IDs.
    Use int, Fraction or None. All orders participate in the comparison.
    Either result may be Infeasible. The lottery protects each fixed hit set
    in expectation, while the fixed order protects every hit set directly.
    """
    p, d, bounds = _prepare(costs, orders, caps, limits)
    if not p:
        empty = Lottery((), (), Fraction(1), (), (), (), (Fraction(1),), (), 1)
        return Plan(p, d, bounds, Fixed(Fraction(1), ()), empty, 0)
    q = lcm(*(x.denominator for x in bounds))
    scaled = [x.numerator * (q // x.denominator) for x in bounds]
    by_limit = sorted(range(len(p)), key=scaled.__getitem__)
    by_best = sorted(range(len(p)), key=d.__getitem__)
    fixed, lottery = _failures(p, scaled, q, by_limit)
    scans = 0
    if fixed is None:
        fixed = _fixed(p, d, scaled, q, by_limit, by_best)
    if lottery is None:
        lottery, scans = _expected(p, d, scaled, q, by_limit, by_best)
    return Plan(p, d, bounds, fixed, lottery, scans)
