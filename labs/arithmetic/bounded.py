"""Exact product ordering and multiply-divide for large Python integers.

Public operations accept integer-indexable values, including signed integers.
A certified leading interval handles well-separated products and small
quotients. When that interval is inconclusive the full integers decide.
"""
from operator import index

__all__ = ["compare_products", "compare_ratios", "mul_div"]


def _order(p, q):
    return (p > q) - (p < q)


def _positive_order(a, b, c, d, refine=True):
    """All four inputs are positive. Return the sign of a*b - c*d."""
    na, nb, nc, nd = a.bit_length(), b.bit_length(), c.bit_length(), d.bit_length()
    n, m = na + nb, nc + nd
    if n <= 2048 and m <= 2048:
        return _order(a * b, c * d)
    # A product with input lengths summing to n lies in [2^(n-2),2^n).
    if n > m + 1:
        return 1
    if m > n + 1:
        return -1
    for width in (64, 384):
        sa = na - width if na > width else 0
        sb = nb - width if nb > width else 0
        sc = nc - width if nc > width else 0
        sd = nd - width if nd > width else 0
        a0, b0, c0, d0 = a >> sa, b >> sb, c >> sc, d >> sd
        lo = a0 * b0
        hi = (a0 + (sa != 0)) * (b0 + (sb != 0))
        low = c0 * d0
        high = (c0 + (sc != 0)) * (d0 + (sd != 0))
        # Align scales. Similar total lengths ensure the shifts stay small.
        delta = sa + sb - sc - sd
        if delta > 0:
            lo <<= delta
            hi <<= delta
        elif delta < 0:
            low <<= -delta
            high <<= -delta
        if hi < low:
            return -1
        if high < lo:
            return 1
        if width == 64:
            if a == c:
                return _order(b, d)
            if b == d:
                return _order(a, c)
            if a == d:
                return _order(b, c)
            if b == c:
                return _order(a, d)
    if refine and na == nc and nb == nd and a0 == c0 and b0 == d0:
        # All four operands survived the 384-bit prefix test. If their
        # pairwise differences are short, compare (a-c)*b with c*(d-b).
        # Only one re-expression is attempted before the direct fallback.
        u, v = a-c, d-b
        if (u < 0) != (v < 0):
            return -1 if u < 0 else 1
        result = _positive_order(abs(u), b, c, abs(v), False)
        return -result if u < 0 else result
    return _order(a * b, c * d)


def compare_products(a, b, c, d):
    """Return -1, 0 or 1 according as a*b is below, equal to or above c*d.

    Unequal signs, sufficiently different lengths and nonoverlapping prefix
    intervals all avoid forming full products. Close comparisons can cost
    more than the direct expression. Negative operands may need a copy.
    """
    a, b, c, d = index(a), index(b), index(c), index(d)
    if not a or not b:
        return 0 if not c or not d else (1 if (c < 0) != (d < 0) else -1)
    neg = (a < 0) != (b < 0)
    if not c or not d or neg != ((c < 0) != (d < 0)):
        return -1 if neg else 1
    result = _positive_order(abs(a), abs(b), abs(c), abs(d))
    return -result if neg else result


def compare_ratios(a, b, c, d):
    """Return the exact ordering of a/b and c/d, with nonzero denominators."""
    b, d = index(b), index(d)
    if not b or not d:
        raise ZeroDivisionError("ratio denominator is zero")
    result = compare_products(a, d, c, b)
    return -result if (b < 0) != (d < 0) else result


def _enclose(a, b, d, na, nb, nd, width, negative):
    """Return a certified floor, or None when an integer boundary is possible."""
    sa = na - width if na > width else 0
    sb = nb - width if nb > width else 0
    sd = nd - width if nd > width else 0
    x, y, z = a >> sa, b >> sb, d >> sd
    # The positive real ratio lies between lo/den_hi and hi/den_lo.
    # Shift the numerator or denominator after multiplying the small prefixes.
    lo, hi = x * y, (x + (sa != 0)) * (y + (sb != 0))
    den_lo, den_hi = z, z + (sd != 0)
    power = sa + sb - sd
    if power >= 0:
        lo <<= power
        hi <<= power
    else:
        den_lo <<= -power
        den_hi <<= -power
    if negative:
        q = (-lo) // den_hi
        if -hi >= q * den_lo:
            return q
    else:
        q = lo // den_hi
        if hi < (q + 1) * den_lo:
            return q
    return None


def mul_div(a, b, d):
    """Compute (a*b)//d with Python floor semantics for either sign.

    The fast path keeps enough leading bits to resolve a short answer,
    even when the input integers have millions of bits. A wide answer,
    small operands or a possible crossing of an integer boundary use the
    ordinary product and integer division. A zero denominator raises.
    """
    a, b, d = index(a), index(b), index(d)
    if not d:
        raise ZeroDivisionError("integer division by zero")
    if not a or not b:
        return 0
    na, nb, nd = a.bit_length(), b.bit_length(), d.bit_length()
    k = na + nb - nd + 1
    if k <= 0:
        return -1 if (a < 0) ^ (b < 0) ^ (d < 0) else 0
    # Only use the prefix path if its arithmetic will be distinctly smaller.
    if nd < 1024 or 3 * k > nd:
        return (a * b) // d
    negative = (a < 0) ^ (b < 0) ^ (d < 0)
    x, y, z = abs(a), abs(b), abs(d)
    for guard in (48, 256):
        q = _enclose(x, y, z, na, nb, nd, k + guard, negative)
        if q is not None:
            return q
    return (a * b) // d
