"""Exact sums of piecewise integer polynomials on a half-open interval."""

from math import isqrt


def _points(a, b, c):
    """Return the distinct integer roots in increasing order, unless constant."""
    if not a:
        x = -c // b
        return (x,) if b * x == -c else ()
    disc = b * b - 4 * a * c
    if disc < 0:
        return ()
    radius = isqrt(disc)
    if radius * radius != disc:
        return ()
    if a < 0:
        a, b = -a, -b
    width = 2 * a
    x, y = (-b - radius) // width, (-b + radius) // width
    left = width * x == -b - radius
    right = width * y == -b + radius
    if left:
        return (x, y) if right and x != y else (x,)
    return (y,) if right else ()


def _guard(node, lo, hi):
    _, op, a, b, c, yes, no = node
    if op == "==" or op == "!=":
        if op == "!=":
            yes, no = no, yes
        if not a and not b:
            return _pieces(yes if c == 0 else no, lo, hi)
        parts = []
        for x in _points(a, b, c):
            if lo <= x < hi:
                if lo < x:
                    parts.extend(_pieces(no, lo, x))
                parts.extend(_pieces(yes, x, x + 1))
                lo = x + 1
        if not parts:
            return _pieces(no, lo, hi)
        if lo < hi:
            parts.extend(_pieces(no, lo, hi))
        return parts

    # Convert the selected set to f <= 0. On integers its complement is
    # 1-f <= 0, which lets us make the leading coefficient positive.
    if op == ">" or op == ">=":
        yes, no = no, yes
    if op == "<" or op == ">=":
        c += 1
    if a < 0 or (not a and b < 0):
        a, b, c = -a, -b, 1 - c
        yes, no = no, yes

    if a:
        disc = b * b - 4 * a * c
        if disc < 0:
            return _pieces(no, lo, hi)
        # |2*a*x + b| <= floor(sqrt(disc)). Use floor division on
        # both sides, negating the left quotient to obtain a ceiling.
        radius = isqrt(disc)
        first = -((radius + b) // (2 * a))
        end = (radius - b) // (2 * a) + 1
    elif b:
        first, end = lo, -c // b + 1
    else:
        return _pieces(yes if c <= 0 else no, lo, hi)

    first, end = max(lo, first), min(hi, end)
    if first >= end:
        return _pieces(no, lo, hi)
    if first == lo and end == hi:
        return _pieces(yes, lo, hi)
    parts = _pieces(no, lo, first) if lo < first else []
    parts.extend(_pieces(yes, first, end))
    if end < hi:
        parts.extend(_pieces(no, end, hi))
    return parts


def _combine(op, a, b):
    """Coefficients are in ascending order. Never modify either input."""
    if len(a) == len(b) == 1:
        if op == "+":
            return (a[0] + b[0],)
        if op == "-":
            return (a[0] - b[0],)
        return (a[0] * b[0],)
    if op == "*":
        if len(a) > len(b):
            a, b = b, a
        if len(a) == 1:
            if a[0] == 0:
                return (0,)
            if a[0] == 1:
                return b
            return tuple(a[0] * value for value in b)
        coeff = [0] * (len(a) + len(b) - 1)
        for i, x in enumerate(a):
            if x:
                for j, y in enumerate(b):
                    coeff[i + j] += x * y
    else:
        if op == "+" and len(a) < len(b):
            a, b = b, a
        coeff = list(a)
        if op == "+":
            for i, value in enumerate(b):
                coeff[i] += value
        else:
            if len(a) < len(b):
                coeff.extend([0] * (len(b) - len(a)))
            for i, value in enumerate(b):
                coeff[i] -= value
        while len(coeff) > 1 and not coeff[-1]:
            coeff.pop()
    return tuple(coeff)


def _pieces(node, lo, hi):
    """Ordered (exclusive end, polynomial) pairs covering exactly [lo, hi)."""
    if type(node) is int:
        return [(hi, (node,))]
    if node == "x":
        return [(hi, (0, 1))]
    op = node[0]
    if op == "if":
        return _guard(node, lo, hi)
    a = _pieces(node[1], lo, hi)
    if op == "*" and len(a) == 1 and a[0][1] == (0,):
        return a
    b = _pieces(node[2], lo, hi)
    if len(a) == 1:
        left = a[0][1]
        if len(b) == 1:
            return [(hi, _combine(op, left, b[0][1]))]
        return [(end, _combine(op, left, right)) for end, right in b]
    if len(b) == 1:
        right = b[0][1]
        return [(end, _combine(op, left, right)) for end, left in a]

    # Merge both ordered partitions. Move both cursors on a shared edge.
    i = j = 0
    merged = []
    while i < len(a):
        u, left = a[i]
        v, right = b[j]
        merged.append((min(u, v), _combine(op, left, right)))
        if u <= v:
            i += 1
        if v <= u:
            j += 1
    return merged


def _prefix(p, n):
    """Sum a polynomial of degree two through eight at 0,...,n-1."""
    if not n:
        return 0
    t = n * (n - 1) // 2
    squares = t * (2 * n - 1) // 3
    result = p[0] * n + p[1] * t + p[2] * squares
    size = len(p)
    if size > 3:
        cubes = t * t
        result += p[3] * cubes
        if size > 4:
            result += p[4] * (squares * (6 * t - 1) // 5)
        if size > 5:
            result += p[5] * (cubes * (4 * t - 1) // 3)
        if size > 6:
            result += p[6] * (squares * (12 * cubes - 6 * t + 1) // 7)
        if size > 7:
            result += p[7] * (cubes * (6 * cubes - 4 * t + 1) // 3)
        if size > 8:
            result += p[8] * (squares * (40 * cubes * (t - 1) + 18 * t - 3) // 15)
    return result


def solve(n, expr):
    """Return the exact signed total for the prescribed expression grammar."""
    if not n:
        return 0
    # Linearity avoids merging partitions from unrelated addends. A
    # product of two varying costs still needs their joint partition.
    if type(expr) is int:
        return n * expr
    if expr == "x":
        return n * (n - 1) // 2
    op = expr[0]
    if op == "+":
        return solve(n, expr[1]) + solve(n, expr[2])
    if op == "-":
        return solve(n, expr[1]) - solve(n, expr[2])
    if op == "*":
        if type(expr[1]) is int:
            return expr[1] * solve(n, expr[2])
        if type(expr[2]) is int:
            return expr[2] * solve(n, expr[1])
    total = start = 0
    for end, p in _pieces(expr, 0, n):
        width = end - start
        if len(p) == 1:
            total += width * p[0]
        elif len(p) == 2:
            total += width * p[0] + p[1] * (width * (start + end - 1) // 2)
        elif width == 1:
            value = 0
            for c in reversed(p):
                value = value * start + c
            total += value
        else:
            total += _prefix(p, end) - _prefix(p, start)
        start = end
    return total
