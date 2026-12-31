"""Exact integer totals of piecewise polynomials on a half-open index range."""

from math import isqrt


def _regions(node, start, stop):
    """Return ordered pairs of exclusive end and active child."""
    _, op, a, b, c, yes, no = node
    if stop == start + 1:
        # An enclosing test has isolated a single index.
        c += start * (a*start + b)
        a = b = 0
    flipped = (a or b) < 0
    if flipped:
        a, b, c = -a, -b, -c

    if op == "==" or op == "!=":
        if op == "!=":
            yes, no = no, yes
        if a:
            disc = b*b - 4*a*c
            if disc < 0:
                return ((stop, no),)
            root = isqrt(disc)
            if root*root != disc:
                return ((stop, no),)
            numerators, denominator = (-b - root, root - b), 2*a
        elif b:
            numerators, denominator = (-c,), b
        else:
            return ((stop, yes if c == 0 else no),)

        out = []
        for numerator in numerators:
            x = numerator // denominator
            if start <= x < stop and x * denominator == numerator:
                if start < x:
                    out.append((x, no))
                out.append((x + 1, yes))
                start = x + 1  # A repeated root is now outside the interval.
        if start < stop:
            out.append((stop, no))
        return out

    # Select the child for the lower side of the normalized polynomial.
    # Taking the complement changes a strict comparison to inclusive and vice versa.
    if (op[0] == ">") != flipped:
        yes, no = no, yes
        strict = len(op) == 2
    else:
        strict = len(op) == 1
    if a:
        # (2*a*x+b)^2 <= discriminant, reduced by one for strict inequality.
        limit = b*b - 4*a*c - strict
        if limit < 0:
            return ((stop, no),)
        radius = isqrt(limit)
        lo = max(start, -((b + radius) // (2*a)))
        hi = min(stop, (radius - b) // (2*a) + 1)
    elif b:
        lo = start
        hi = min(stop, (-c - strict) // b + 1)
    else:
        return ((stop, yes if c <= -strict else no),)

    if lo >= hi:
        return ((stop, no),)
    if lo == start:
        if hi == stop:
            return ((stop, yes),)
        return ((hi, yes), (stop, no))
    if hi == stop:
        return ((lo, no), (stop, yes))
    return ((lo, no), (hi, yes), (stop, no))


def _combine(op, left, right):
    """Coefficients are in ascending degree order."""
    if op == "*":
        if len(left) > len(right):
            left, right = right, left
        if len(left) == 1:
            scale = left[0]
            if scale == 0:
                return left
            if scale == 1:
                return right
            if len(right) == 1:
                return (scale * right[0],)
            return tuple(scale * v for v in right)
        product = [0] * (len(left) + len(right) - 1)
        for i, u in enumerate(left):
            if u:
                for j, v in enumerate(right):
                    product[i+j] += u*v
        return tuple(product)

    if len(right) == 1:
        change = right[0] if op == "+" else -right[0]
        return (left[0] + change,) + left[1:]
    if len(left) == 1 and op == "+":
        return (left[0] + right[0],) + right[1:]
    out = list(left) + [0] * (len(right) - len(left))
    if op == "+":
        for j, v in enumerate(right):
            out[j] += v
    else:
        for j, v in enumerate(right):
            out[j] -= v
    while len(out) > 1 and not out[-1]:
        out.pop()
    return tuple(out)


def _pieces(node, start, stop):
    # A single polynomial needs no list of boundaries.
    if type(node) is int:
        return (node,)
    if node == "x":
        return (start,) if stop == start + 1 else (0, 1)
    op = node[0]
    if op == "if":
        regions = _regions(node, start, stop)
        if len(regions) == 1:
            return _pieces(regions[0][1], start, stop)
        out = []
        for end, child in regions:
            part = _pieces(child, start, end)
            if type(part) is tuple:
                out.append((end, part))
            else:
                out.extend(part)
            start = end
        return out

    left = _pieces(node[1], start, stop)
    if op == "*" and left == (0,):
        return left
    right = _pieces(node[2], start, stop)
    if op == "*" and right == (0,):
        return right
    if type(left) is tuple:
        if type(right) is tuple:
            return _combine(op, left, right)
        return [(end, _combine(op, left, p)) for end, p in right]
    if type(right) is tuple:
        return [(end, _combine(op, p, right)) for end, p in left]

    # Both lists cover this same interval. Their common refinement needs
    # only one pass and never enumerates pairs of disjoint pieces.
    i = j = 0
    out = []
    while True:
        a, p = left[i]
        b, q = right[j]
        end = min(a, b)
        out.append((end, _combine(op, p, q)))
        if end == stop:
            return out
        if a == end:
            i += 1
        if b == end:
            j += 1


def _prefix(p, t):
    """Factored sums of x**k for 0 <= x < t, through degree eight."""
    q = t * (t - 1)
    r = q * (2*t - 1)
    value = p[0]*t + p[1]*(q//2) + p[2]*(r//6)
    if len(p) >= 4:
        square = q*q
        value += p[3]*(square//4)
    if len(p) >= 5:
        value += p[4]*(r*(3*q-1)//30)
    if len(p) >= 6:
        value += p[5]*(square*(2*q-1)//12)
    if len(p) >= 7:
        value += p[6]*(r*(3*square-3*q+1)//42)
    if len(p) >= 8:
        value += p[7]*(square*(3*square-4*q+2)//24)
    if len(p) >= 9:
        value += p[8]*(r*((5*q-10)*square+9*q-3)//90)
    return value


def _interval(p, start, stop):
    if len(p) == 1:
        return p[0] * (stop - start)
    if len(p) == 2:
        return (stop - start) * (2*p[0] + p[1]*(start + stop - 1)) // 2
    if stop == start + 1:
        value = 0
        for coefficient in reversed(p):
            value = value * start + coefficient
        return value
    if start == 0:
        return _prefix(p, stop)
    return _prefix(p, stop) - _prefix(p, start)


def solve(n, expr):
    """Total the legal cost tree at indices 0 through n-1."""
    if not n:
        return 0
    pieces = _pieces(expr, 0, n)
    if type(pieces) is tuple:
        return _interval(pieces, 0, n)
    total = start = 0
    for end, p in pieces:
        total += _interval(p, start, end)
        start = end
    return total
