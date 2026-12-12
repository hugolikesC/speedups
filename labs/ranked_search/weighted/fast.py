"""Exact favorite-capped expected work in O(n log n) arithmetic operations."""

from fractions import Fraction
from functools import cmp_to_key
from heapq import merge


def _feasible(p, fav, f, ranked, d, a, b, s, t):
    """Test beta = (a/b) * (s/t) by merging the two effective deadline streams."""
    favorite = ((t*f[i], i) for i in fav if t*f[i] < s*d[i])
    best = ((s*d[i], i) for i in ranked if t*f[i] >= s*d[i])
    weight = gap = 0
    for limit, i in merge(favorite, best):
        weight += p[i]
        gap += p[i] * (b*t*weight - a*limit)
        if gap > 0:
            return False
    return True


def expected(p, fav, f, ranked, d, cap):
    """Use the validated inputs of guarded._expected, with cap >= 1.

    fav and ranked order the job IDs by favorite and best completion times.
    Return the optimal Fraction, a tight witness in effective deadline order,
    and the number of feasibility scans including one final prefix-pair scan.
    """
    if not p:
        return Fraction(1), (), 0
    a, b = cap.numerator, cap.denominator
    # Sort by f_i / d_i without reducing fractions or building a hash table.
    def compare(i, j):
        return f[i]*d[j] - f[j]*d[i]

    points = []
    for i in sorted(fav, key=cmp_to_key(compare)):
        if not points or compare(points[-1], i):
            points.append(i)
    lo, hi = -1, len(points) - 1  # The largest breakpoint is always feasible.
    scans = 0
    while hi - lo > 1:
        mid = (lo + hi) // 2
        scans += 1
        i = points[mid]
        if _feasible(p, fav, f, ranked, d, a, b, f[i], d[i]):
            hi = mid
        else:
            lo = mid

    # Equality belongs to the best side. A tight witness needs a nonempty B part.
    s, t = f[points[hi]], d[points[hi]]
    A = [i for i in fav if t*f[i] < s*d[i]]
    B = [i for i in ranked if t*f[i] >= s*d[i]]
    weight = top = slope = left = 0
    num, den = 0, 1
    for right, j in enumerate(B, 1):
        weight += p[j]
        top += b * p[j] * weight
        slope += p[j] * d[j]
        while left < len(A):
            i = A[left]
            gain = b*(weight + p[i]) - a*f[i]
            if gain < 0:
                break
            weight += p[i]
            top += p[i] * gain
            left += 1
        if top * den > num * slope:
            num, den = top, slope
            take_A, take_B = left, right

    beta = Fraction(num, b*den)
    ac, bc = a*beta.denominator, b*beta.numerator
    witness = tuple(i for _, _, i in merge(
        ((ac*f[i], 0, i) for i in A[:take_A]),
        ((bc*d[i], 1, i) for i in B[:take_B])))
    return beta, witness, scans + 1
