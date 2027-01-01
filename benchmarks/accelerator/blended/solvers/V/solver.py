"""Integrate a piecewise cubic by its changes at integer boundaries.

Build each subtree only on the spans where it contributes. A uniform result
is an integer or a dense coefficient tuple. Only actual splits need a list.
At adjacent endpoints the two prefix sums combine by linearity.
"""

from math import isqrt
from operator import add, sub, mul, eq, ne, lt, le, gt, ge


_OP = {"+": add, "-": sub, "*": mul}
_TEST = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}
_FLIP = {"==": "==", "!=": "!=", "<": ">", "<=": ">=", ">": "<", ">=": "<="}
_X = (0, 1, 0, 0, 0, 0, 0, 0, 0, 0)
_Y = (0, 0, 1, 0, 0, 0, 0, 0, 0, 0)


def _point(node, x, y):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node == "y":
        return y
    op = node[0]
    if op == "if":
        _, var, rel, u, v, w, yes, no = node
        t = x if var == "x" else y
        return _point(yes if _TEST[rel]((u*t + v)*t + w, 0) else no, x, y)
    return _OP[op](_point(node[1], x, y), _point(node[2], x, y))


def _combine(op, p, q):
    if type(p) is int:
        if type(q) is int:
            return _OP[op](p, q)
        if op == "-":
            return (p - q[0],) + tuple(-v for v in q[1:])
        p, q = q, p
    if type(q) is int:
        if not q:
            return 0 if op == "*" else p
        if op != "*":
            return (_OP[op](p[0], q),) + p[1:]
        if q == 1:
            return p
        a, b, c, d, e, f, g, h, i, j = p
        return a*q, b*q, c*q, d*q, e*q, f*q, g*q, h*q, i*q, j*q
    if op != "*":
        return tuple(map(_OP[op], p, q))

    # Two nonscalar factors have combined degree at most three. Put
    # the possible quadratic first and multiply it by the affine factor.
    if q[3] or q[4] or q[5]:
        p, q = q, p
    a, b, c, d, e, f = p[:6]
    k, s, t = q[:3]
    return (a*k, b*k+a*s, c*k+a*t, d*k+b*s, e*k+b*t+c*s, f*k+c*t,
            d*s, d*t+e*s, e*t+f*s, f*t)


def _merge(op, left, right):
    if type(left) is not list:
        if type(right) is not list:
            return _combine(op, left, right)
        return [(end, _combine(op, left, q)) for end, q in right]
    if type(right) is not list:
        return [(end, _combine(op, p, right)) for end, p in left]

    # Both partitions have the same last endpoint. Advance both on ties.
    out = []
    i = j = 0
    while i < len(left):
        a, p = left[i]
        b, q = right[j]
        out.append((min(a, b), _combine(op, p, q)))
        i += a <= b
        j += b <= a
    return out


def _branches(node, start, stop, line):
    _, var, rel, u, v, w, yes, no = node
    if not (u or v):
        return [(stop, yes if _TEST[rel](w, 0) else no)]
    if var == "y":
        a, b, d = line
        if not a:
            return [(stop, yes if _TEST[rel]((u*b + v)*b + w, 0) else no)]
        if a < 0:
            # Use -y as an increasing test variable, preserving floor ties.
            a, b, v = -a, d - 1 - b, -v

    # Normalize to a positive leading coefficient, then to <= or ==.
    if u < 0 or (u == 0 and v < 0):
        u, v, w, rel = -u, -v, -w, _FLIP[rel]
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    equality = rel in ("==", "!=")
    if rel in ("<", ">="):
        w += 1

    if not u:
        top, remainder = divmod(-w, v)
        if equality and remainder:
            return [(stop, no)]
        bands = ((top if equality else None, top + 1),)
    else:
        # (2*u*t + v)^2 <= discriminant is an exact integer interval.
        disc = v*v - 4*u*w
        if disc < 0:
            return [(stop, no)]
        width = isqrt(disc)
        twice = 2*u
        if equality:
            if width*width != disc:
                return [(stop, no)]
            bands = []
            for numerator in (-v-width, -v+width):
                root, rem = divmod(numerator, twice)
                if not rem:
                    bands.append((root, root + 1))
        else:
            bands = ((-((v + width) // twice), (width - v) // twice + 1),)

    # Pull back each half-open band. A skipped y level maps to no indices.
    out = []
    for lo, hi in bands:
        if var == "y":
            if lo is not None:
                lo = (lo*d - b + a - 1) // a
            hi = (hi*d - b + a - 1) // a
        if lo is None or lo < start:
            lo = start
        if hi > stop:
            hi = stop
        if lo >= hi:
            continue
        if start < lo:
            out.append((lo, no))
        out.append((hi, yes))
        start = hi
    if start < stop:
        out.append((stop, no))
    return out


def _build(node, start, stop, line):
    if type(node) is int:
        return node
    if node == "x":
        return _X
    if node == "y":
        return _Y if line[0] else line[1]
    if node[0] != "if":
        left = _build(node[1], start, stop, line)
        right = _build(node[2], start, stop, line)
        return _merge(node[0], left, right)
    spans = _branches(node, start, stop, line)
    if len(spans) == 1:
        return _build(spans[0][1], start, stop, line)
    result = []
    for end, child in spans:
        part = _build(child, start, end, line)
        if type(part) is list:
            result.extend(part)
        else:
            result.append((end, part))
        start = end
    return result


def _single(coeff, x, y):
    c0, c1, c2, c3, c4, c5, c6, c7, c8, c9 = coeff
    return (c0 + x*(c1 + x*(c3 + x*c6))
            + y*(c2 + x*(c4 + x*c7) + y*(c5 + x*c8 + y*c9)))


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if n <= 3:
        answer = 0
        for x in range(n):
            answer += _point(expr, x, (a*x + b) // d)
        return answer

    # A monotone schedule with equal endpoints is constant throughout.
    if -d < a < d and b // d == (a*(n-1) + b) // d:
        a, b, d = 0, b // d, 1
    parts = _build(expr, 0, n, (a, b, d))
    if type(parts) is not list:
        return parts*n if type(parts) is int else total(n, a, b, d, parts)

    # The running answer corrects the base polynomial on [0, cut).
    # A new base needs just prefix(cut, old - new). For a single
    # exceptional point, pay its difference and keep the old base.
    answer = 0
    cut, base = parts[0]
    for end, poly in parts[1:]:
        if base != poly:
            delta = _combine("-", base, poly)
            if end == cut + 1:
                answer -= delta if type(delta) is int else _single(delta, cut, (a*cut+b)//d)
            else:
                answer += cut*delta if type(delta) is int else total(cut, a, b, d, delta)
                base = poly
        cut = end
    return answer + (n*base if type(base) is int else total(n, a, b, d, base))
