"""Exact favorite-cap solver using scaled quotient keys and a prefix-pair scan."""
from fractions import Fraction
from heapq import merge

from integer_lottery import _protect


def _feasible(p, fav, f, ranked, d, a, b, s, t, keys, cut):
    """Check beta = (a/b)*(s/t) by maximizing over two prefixes."""
    n = len(p)
    left = load = gap = 0
    sa, tb = s*a, t*b
    for j in ranked:
        if keys[j] < cut:
            continue
        w = p[j]
        load += w
        gap += w*(tb*load - sa*d[j])
        # Extend the favorite prefix to its current maximum. Later gains
        # have nonincreasing sign, and adding more best jobs moves this
        # maximizing prefix only forward.
        while left < n:
            i = fav[left]
            if keys[i] >= cut:
                left += 1
                continue
            gain = b*(load+p[i])-a*f[i]
            if gain < 0:
                break
            load += p[i]
            gap += t*p[i]*gain
            left += 1
        if gap > 0:
            return False
    return True


def expected_integer(p, fav, f, ranked, d, cap):
    """A drop-in for fast.expected on the same validated, ranked data."""
    if not p:
        return Fraction(1), (), 0
    a, b = cap.numerator, cap.denominator
    # Distinct f_i/d_i differ by at least 1/max(d)**2.
    shift = 2*d[ranked[-1]].bit_length()
    keys = [(x << shift)//y for x, y in zip(f, d)]
    points = []
    for i in sorted(fav, key=keys.__getitem__):
        if not points or keys[i] != keys[points[-1]]:
            points.append(i)
    lo, hi = -1, len(points)-1
    scans = 0
    while hi-lo > 1:
        mid = (lo+hi)//2
        scans += 1
        i = points[mid]
        if _feasible(p, fav, f, ranked, d, a, b, f[i], d[i], keys, keys[i]):
            hi = mid
        else:
            lo = mid

    # Retain the original final pair scan and witness tie rules.
    cut = keys[points[hi]]
    A = [i for i in fav if keys[i] < cut]
    B = [i for i in ranked if keys[i] >= cut]
    load = top = slope = left = 0
    num, den = 0, 1
    for right, j in enumerate(B, 1):
        w = p[j]
        load += w
        top += b*w*load
        slope += w*d[j]
        while left < len(A):
            i = A[left]
            gain = b*(load+p[i]) - a*f[i]
            if gain < 0:
                break
            load += p[i]
            top += p[i]*gain
            left += 1
        if top*den > num*slope:
            num, den = top, slope
            take_A, take_B = left, right

    beta = Fraction(num, b*den)
    ac, bc = a*beta.denominator, b*beta.numerator
    witness = tuple(i for _, _, i in merge(
        ((ac*f[i], 0, i) for i in A[:take_A]),
        ((bc*d[i], 1, i) for i in B[:take_B])))
    return beta, witness, scans+1


def protect_compact(costs, orders, cap=Fraction(11, 10)):
    """Full planner with the integer search, deterministic scan and lottery."""
    return _protect(costs, orders, cap, expected_integer)
