"""Exact sums of piecewise polynomial costs on nonnegative integer indices."""

from bisect import bisect_left
from math import isqrt
from operator import add, eq, ge, gt, le, lt, mul, ne, sub


# Represent P by P(2**960). With at most 48 leaves the sum of absolute
# coefficients is at most 10**288. Even two such sums fit below 2**959.
_BITS = 960
_X = 1 << _BITS
_HALF = _X >> 1
_MASK = _X - 1
_ARITH = {"+": add, "-": sub, "*": mul}
_COMPARE = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}
_FLIP = {"<": ">", "<=": ">=", "==": "==", "!=": "!=", ">=": "<=", ">": "<"}


def _prefix(p, n):
    """Sum P(x) for x below n, extracting signed digits only as needed."""
    if p.bit_length() < _BITS:
        return n * p
    q = p + _HALF
    total = n * ((q & _MASK) - _HALF)
    if n == 1:
        return total

    # The first three power sums are triangular, square and cube sums.
    p = q >> _BITS
    t = n * (n - 1)
    s1 = t >> 1
    if p.bit_length() < _BITS:
        return total + p * s1
    q = p + _HALF
    total += ((q & _MASK) - _HALF) * s1
    p = q >> _BITS
    s2 = s1 * (2 * n - 1) // 3
    if p.bit_length() < _BITS:
        return total + p * s2
    q = p + _HALF
    total += ((q & _MASK) - _HALF) * s2
    p = q >> _BITS
    s3 = s1 * s1
    if p.bit_length() < _BITS:
        return total + p * s3

    # Factor the higher power sums through s2 (even) and s3 (odd).
    q = p + _HALF
    total += ((q & _MASK) - _HALF) * s3
    p = q >> _BITS
    s4 = s2 * (3 * t - 1) // 5
    if p.bit_length() < _BITS:
        return total + p * s4
    q = p + _HALF
    total += ((q & _MASK) - _HALF) * s4
    p = q >> _BITS
    s5 = s3 * (2 * t - 1) // 3
    if p.bit_length() < _BITS:
        return total + p * s5
    q = p + _HALF
    total += ((q & _MASK) - _HALF) * s5
    p = q >> _BITS
    s6 = s2 * ((3 * t - 3) * t + 1) // 7
    if p.bit_length() < _BITS:
        return total + p * s6
    q = p + _HALF
    total += ((q & _MASK) - _HALF) * s6
    p = q >> _BITS
    s7 = s3 * ((3 * t - 4) * t + 2) // 6
    if p.bit_length() < _BITS:
        return total + p * s7
    q = p + _HALF
    total += ((q & _MASK) - _HALF) * s7
    s8 = s2 * (((5 * t - 10) * t + 9) * t - 3) // 15
    return total + (q >> _BITS) * s8


def _combine(op, left, right):
    """Merge sorted (exclusive end, polynomial) runs on the same domain."""
    if type(left) is int:
        return [(end, op(left, p)) for end, p in right]
    if type(right) is int:
        return [(end, op(p, right)) for end, p in left]
    if left is right:
        return [(end, op(p, p)) for end, p in left]
    result = []
    i = j = 0
    while i < len(left):
        u, p = left[i]
        v, q = right[j]
        if u < v:
            result.append((u, op(p, q)))
            i += 1
        else:
            result.append((v, op(p, q)))
            j += 1
            if u == v:
                i += 1
    return result


def _split(first, second, cut, lo, hi):
    """A single switch needs only a concatenation of the two runs."""
    if cut <= lo:
        return _build(second, lo, hi)
    if cut >= hi:
        return _build(first, lo, hi)
    left = _build(first, lo, cut)
    right = _build(second, cut, hi)
    if type(left) is int:
        if left == right:
            return left
        left = [(cut, left)]
    if type(right) is int:
        left.append((hi, right))
    else:
        left.extend(right)
    return left


def _stitch(first, second, boundaries, lo, hi):
    """Switch branches at each boundary, building each subtree at most once."""
    cuts = []
    for x in boundaries:
        if x <= lo:
            first, second = second, first
        elif x < hi:
            cuts.append(x)
        else:
            break
    if not cuts:
        return _build(first, lo, hi)
    if len(cuts) == 1:
        return _split(first, second, cuts[0], lo, hi)

    # Use the smallest enclosing span even when a branch owns two ends.
    odd = len(cuts) & 1
    left = _build(first, lo, cuts[-1] if odd else hi)
    right = _build(second, cuts[0], hi if odd else cuts[-1])
    if type(left) is int and left == right:
        return left
    out = []
    cuts.append(hi)
    for stop in cuts:
        if type(left) is int:
            out.append((stop, left))
        else:
            # Endpoints are exclusive. Skip any pieces hidden by the other
            # branch, then clip the last visible piece at the next switch.
            i = bisect_left(left, (lo + 1,))
            while left[i][0] < stop:
                out.append(left[i])
                i += 1
            out.append((stop, left[i][1]))
        lo = stop
        left, right = right, left
    return out


def _condition(node, lo, hi):
    _, rel, a, b, c, yes, no = node
    if yes == no:
        return _build(yes, lo, hi)
    if (not a and not b) or hi - lo == 1:
        test = _COMPARE[rel]((a * lo + b) * lo + c, 0)
        return _build(yes if test else no, lo, hi)
    if a < 0 or (not a and b < 0):
        a, b, c = -a, -b, -c
        rel = _FLIP[rel]

    # Reduce every relation to equality or a non-strict upper bound.
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    exact = rel in ("==", "!=")
    if rel in ("<", ">="):
        c += 1
    if not a:
        if not exact:
            return _split(yes, no, (-c) // b + 1, lo, hi)
        end, residue = divmod(-c, b)
        if residue:
            return _build(no, lo, hi)
        return _stitch(no, yes, (end, end + 1), lo, hi)

    # For a > 0, q(x) <= 0 iff (2*a*x + b)**2 <= b*b - 4*a*c.
    disc = b * b - 4 * a * c
    if disc < 0:
        return _build(no, lo, hi)
    s = isqrt(disc)
    den = a + a
    if not exact:
        start = -((s + b) // den)
        stop = (s - b) // den + 1
        if start >= stop:
            return _build(no, lo, hi)
        return _stitch(no, yes, (start, stop), lo, hi)
    if s * s != disc:
        return _build(no, lo, hi)
    low, r = divmod(-b - s, den)
    high, t = divmod(s - b, den)
    if r and t:
        return _build(no, lo, hi)
    if r:
        low = high
    elif t:
        high = low
    if high <= low + 1:
        return _stitch(no, yes, (low, high + 1), lo, hi)
    return _stitch(no, yes, (low, low + 1, high, high + 1), lo, hi)


def _build(node, lo, hi):
    if type(node) is int:
        return node
    if type(node) is str:
        return 0 if hi == 1 else _X
    kind = node[0]
    if kind == "if":
        return _condition(node, lo, hi)
    _, a, b = node
    if kind == "-" and a == b:
        return 0
    if kind == "*" and (a == "x" or b == "x"):
        # A factor of x shifts the coefficient array exactly one place.
        if hi == 1:
            return 0
        other = _build(b if a == "x" else a, lo, hi)
        if type(other) is int:
            return other << _BITS
        return [(end, p << _BITS) for end, p in other]
    left = _build(a, lo, hi)
    if kind == "*" and left == 0:
        return 0
    right = left if a == b else _build(b, lo, hi)
    op = _ARITH[kind]
    if type(left) is int and type(right) is int:
        return op(left, right)
    if kind == "*" and right == 0:
        return 0
    return _combine(op, left, right)


def solve(n, expr):
    """Return the exact cost over the half-open interval [0, n)."""
    if not n:
        return 0
    pieces = _build(expr, 0, n)
    if type(pieces) is int:
        return _prefix(pieces, n)

    # Adjacent prefix terms share their endpoint. Subtract the packed
    # polynomials before summing, cancelling unchanged coefficients.
    it = iter(pieces)
    end, prev = next(it)
    total = 0
    for stop, current in it:
        if prev != current:
            total += _prefix(prev - current, end)
        end, prev = stop, current
    return total + _prefix(prev, n)
