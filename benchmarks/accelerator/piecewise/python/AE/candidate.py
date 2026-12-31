"""Sum exact conditional costs by merging streams of active polynomials."""

from math import comb, isqrt
from operator import add, mul, sub


def _test(node, lo, hi):
    """Yield the selected branches on successive nonempty subintervals."""
    _, relation, a, b, c, yes, no = node

    # Reduce the predicate to equality or nonpositivity over the integers.
    equal = relation in ("==", "!=")
    if relation in ("!=", ">", ">="):
        yes, no = no, yes
    if relation in ("<", ">="):
        c += 1
    if a < 0 or (not a and b < 0):
        a, b, c = -a, -b, -c
        if not equal:
            yes, no = no, yes
            c += 1

    if a:
        disc = b * b - 4 * a * c
        if disc < 0:
            yield lo, hi, no
            return
        s = isqrt(disc)
        den = 2 * a
        if equal:
            if s * s == disc:
                for numerator in (-b - s, -b + s):
                    root, rem = divmod(numerator, den)
                    if not rem and lo <= root < hi:
                        if lo < root:
                            yield lo, root, no
                        yield root, root + 1, yes
                        lo = root + 1
            if lo < hi:
                yield lo, hi, no
            return

        # (2*a*x + b)^2 <= disc is one possibly empty integer interval.
        start = -((b + s) // den)
        stop = (s - b) // den + 1
    elif b:
        last, rem = divmod(-c, b)
        if equal and rem:
            yield lo, hi, no
            return
        start = last if equal else lo
        stop = last + 1
    else:
        truth = (c == 0) if equal else (c <= 0)
        yield lo, hi, yes if truth else no
        return

    start = max(lo, start)
    stop = min(hi, stop)
    if start >= stop:
        yield lo, hi, no
        return
    if lo < start:
        yield lo, start, no
    yield start, stop, yes
    if stop < hi:
        yield stop, hi, no


def _samples(poly):
    if len(poly) == 9:
        return poly
    slope, base = poly
    if slope == 1 and base == 0:
        return (0, 1, 2, 3, 4, 5, 6, 7, 8)
    if not slope:
        return (base,) * 9
    return tuple(range(base, base + 9 * slope, slope))


def _combine(op, left, right):
    # Affine expressions keep just their slope and intercept.
    if len(left) == len(right) == 2:
        u, v = left
        s, t = right
        if op == "+":
            return u + s, v + t
        if op == "-":
            return u - s, v - t
        if not u:
            return v * s, v * t
        if not s:
            return u * t, v * t
    # The same nine coordinates work for every run, even at a distant index.
    func = mul if op == "*" else add if op == "+" else sub
    return tuple(map(func, _samples(left), _samples(right)))


def _runs(node, lo, hi):
    """Yield each exclusive end and the polynomial valid up to that end."""
    if type(node) is int:
        yield hi, (0, node)
    elif node == "x":
        yield hi, (1, 0)
    elif node[0] == "if":
        for start, stop, child in _test(node, lo, hi):
            yield from _runs(child, start, stop)
    else:
        op, left, right = node
        a = _runs(left, lo, hi)
        b = _runs(right, lo, hi)
        end_a, p = next(a)
        end_b, q = next(b)
        while True:
            end = min(end_a, end_b)
            yield end, _combine(op, p, q)
            if end == hi:
                return
            if end == end_a:
                end_a, p = next(a)
            if end == end_b:
                end_b, q = next(b)


def _total(poly, lo, hi):
    if len(poly) == 2:
        slope, base = poly
        return (hi - lo) * (2 * base + slope * (lo + hi - 1)) // 2
    if hi <= 9:
        return sum(poly[lo:hi])

    # The first entry of each difference row is a Newton coefficient.
    values = list(poly)
    total = values[0] * (hi - lo)
    for order in range(1, 9):
        for i in range(9 - order):
            values[i] = values[i + 1] - values[i]
        if values[0]:
            total += values[0] * (comb(hi, order + 1) - comb(lo, order + 1))
    return total


def _sum(node, lo, hi):
    # Addition and scalar multiplication need no common partition.
    if type(node) is int:
        return (hi - lo) * node
    if node == "x":
        return (hi - lo) * (hi + lo - 1) // 2
    if node[0] == "if":
        total = 0
        for start, stop, child in _test(node, lo, hi):
            total += _sum(child, start, stop)
        return total
    op, left, right = node
    if op == "+":
        return _sum(left, lo, hi) + _sum(right, lo, hi)
    if op == "-":
        return _sum(left, lo, hi) - _sum(right, lo, hi)
    if type(left) is int:
        return left * _sum(right, lo, hi) if left else 0
    if type(right) is int:
        return right * _sum(left, lo, hi) if right else 0

    total = 0
    for end, poly in _runs(node, lo, hi):
        total += _total(poly, lo, end)
        lo = end
    return total


def solve(n, expr):
    return _sum(expr, 0, n) if n else 0
