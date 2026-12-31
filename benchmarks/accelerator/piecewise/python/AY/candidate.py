"""Exact integer sums of guarded polynomials over a finite prefix."""

from math import isqrt


# A constant is an int. Other polynomials are tuples in ascending degree.
# Only functions with breakpoints need a list of (exclusive end, polynomial).
def _poly(op, p, q):
    if type(p) is int and type(q) is int:
        if op == "+":
            return p + q
        return p - q if op == "-" else p * q

    if op == "*":
        if type(q) is int:
            p, q = q, p
        if type(p) is int:
            if p == 0:
                return 0
            if p == 1:
                return q
            if len(q) == 2:
                return (p * q[0], p * q[1])
            return tuple(p * c for c in q)
        if p == (0, 1):
            return (0,) + q
        if q == (0, 1):
            return (0,) + p
        out = [0] * (len(p) + len(q) - 1)
        for i, a in enumerate(p):
            if a:
                for j, b in enumerate(q):
                    out[i + j] += a * b
        return tuple(out)

    if type(q) is int:
        return (p[0] + q if op == "+" else p[0] - q,) + p[1:]
    if type(p) is int:
        if op == "+":
            return (p + q[0],) + q[1:]
        return (p - q[0],) + tuple(-v for v in q[1:])
    m = max(len(p), len(q))
    p += (0,) * (m - len(p))
    q += (0,) * (m - len(q))
    if op == "+":
        out = [a + b for a, b in zip(p, q)]
    else:
        out = [a - b for a, b in zip(p, q)]
    while len(out) > 1 and not out[-1]:
        out.pop()
    return out[0] if len(out) == 1 else tuple(out)


def _append(parts, end, poly):
    if parts and parts[-1][1] == poly:
        parts[-1] = (end, poly)
    else:
        parts.append((end, poly))


def _combine(op, p, q):
    if type(p) is not list and type(q) is not list:
        return _poly(op, p, q)
    if op == "*" and (p == 0 or q == 0):
        return 0
    if type(p) is not list:
        return [(end, _poly(op, p, v)) for end, v in q]
    if type(q) is not list:
        return [(end, _poly(op, v, q)) for end, v in p]

    if p is q and op == "-":
        return 0
    # Each iteration exhausts at least one input interval.
    parts = []
    i = j = 0
    while i < len(p):
        a, u = p[i]
        b, v = q[j]
        _append(parts, min(a, b), _poly(op, u, v))
        if a <= b:
            i += 1
        if b <= a:
            j += 1
    return parts[0][1] if len(parts) == 1 else parts


def _clip(parts, value, start, stop):
    if start >= stop:
        return
    if type(value) is not list:
        _append(parts, stop, value)
        return
    for end, poly in value:
        if end > start:
            if end >= stop:
                _append(parts, stop, poly)
                break
            _append(parts, end, poly)


def _branch(node, n, memo):
    _, op, a, b, c, yes, no = node
    equal = op == "==" or op == "!="
    strict = op == "<" or op == ">="
    if op == ">" or op == ">=" or op == "!=":
        yes, no = no, yes
    # Now the test is ==, < or <=. Normalize the leading sign.
    if a < 0 or (a == 0 and b < 0):
        a, b, c = -a, -b, -c
        if not equal:
            yes, no = no, yes
            strict = not strict

    second = None
    if not a:
        if not b:
            take = c == 0 if equal else (c < 0 if strict else c <= 0)
            return _build(yes if take else no, n, memo)
        if equal:
            lo, rem = divmod(-c, b)
            if rem:
                return _build(no, n, memo)
            hi = lo + 1
        else:
            lo = 0
            hi = -(c // b) if strict else (-c) // b + 1
    else:
        # 4a*q(x) = (2ax+b)^2 - discriminant. Strictness subtracts one
        # from the maximum allowed integer square before taking its root.
        disc = b * b - 4 * a * c - strict
        if disc < 0:
            return _build(no, n, memo)
        radius = isqrt(disc)
        scale = 2 * a
        if equal:
            if radius * radius != disc:
                return _build(no, n, memo)
            lo, rem = divmod(-b - radius, scale)
            right, other_rem = divmod(radius - b, scale)
            if rem or not 0 <= lo < n:
                if other_rem or not 0 <= right < n:
                    return _build(no, n, memo)
                lo = right
            hi = lo + 1
            if not other_rem and hi <= right < n:
                if right == hi:
                    hi += 1
                else:
                    second = right
        else:
            lo = -((radius + b) // scale)
            hi = (radius - b) // scale + 1

    if hi <= 0 or lo >= n or lo >= hi:
        return _build(no, n, memo)
    if lo <= 0 and hi >= n:
        return _build(yes, n, memo)
    inside = _build(yes, n, memo)
    outside = _build(no, n, memo)
    if inside == outside:
        return inside
    if second is None and type(inside) is not list and type(outside) is not list:
        if lo <= 0:
            return [(hi, inside), (n, outside)]
        if hi >= n:
            return [(lo, outside), (n, inside)]
        return [(lo, outside), (hi, inside), (n, outside)]

    parts = []
    _clip(parts, outside, 0, lo)
    _clip(parts, inside, max(lo, 0), min(hi, n))
    if second is not None:
        _clip(parts, outside, hi, second)
        _clip(parts, inside, second, second + 1)
        hi = second + 1
    _clip(parts, outside, hi, n)
    return parts[0][1] if len(parts) == 1 else parts


def _build(node, n, memo):
    if type(node) is int:
        return node
    if node == "x":
        return (0, 1)
    cached = memo.get(node)
    if cached is not None:
        return cached
    op = node[0]
    if op == "if":
        result = _branch(node, n, memo)
    else:
        p = _build(node[1], n, memo)
        if op == "*" and p == 0:
            result = 0
        else:
            result = _combine(op, p, _build(node[2], n, memo))
    memo[node] = result
    return result


def _prefix(p, n):
    # Power sums through degree eight in terms of the triangular number t.
    if not n:
        return 0
    if type(p) is int:
        return n * p
    t = n * (n - 1) // 2
    s = n * p[0] + t * p[1]
    m = len(p)
    if m > 2:
        v = t * (2 * n - 1)
        s += p[2] * (v // 3)
    if m > 3:
        u = t * t
        s += p[3] * u
    if m > 4:
        s += p[4] * (v * (6 * t - 1) // 15)
    if m > 5:
        s += p[5] * (u * (4 * t - 1) // 3)
    if m > 6:
        s += p[6] * (v * (12 * u - 6 * t + 1) // 21)
    if m > 7:
        s += p[7] * (u * (6 * u - 4 * t + 1) // 3)
    if m > 8:
        s += p[8] * (v * (40 * u * (t - 1) + 18 * t - 3) // 45)
    return s


def _total(n, pieces):
    if type(pieces) is not list:
        return _prefix(pieces, n)
    total = start = 0
    for end, poly in pieces:
        width = end - start
        if type(poly) is int:
            total += width * poly
        elif len(poly) == 2:
            total += width * (2 * poly[0] + (start + end - 1) * poly[1]) // 2
        elif width == 1:
            value = 0
            for c in reversed(poly):
                value = value * start + c
            total += value
        else:
            total += _prefix(poly, end) - _prefix(poly, start)
        start = end
    return total


def solve(n, expr):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if expr == "x":
        return n * (n - 1) // 2
    op = expr[0]
    if op == "if":
        return _total(n, _branch(expr, n, {}))

    # At the root, summation commutes with addition and scalar products.
    # This avoids merging independently changing terms just to sum them.
    memo = {}
    p = _build(expr[1], n, memo)
    if op == "*" and p == 0:
        return 0
    q = _build(expr[2], n, memo)
    if op == "+":
        return 2 * _total(n, p) if p is q else _total(n, p) + _total(n, q)
    if op == "-":
        return 0 if p is q else _total(n, p) - _total(n, q)
    if type(p) is int:
        return p * _total(n, q)
    if type(q) is int:
        return q * _total(n, p)
    return _total(n, _combine(op, p, q))
