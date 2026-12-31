"""Exact integer totals for polynomial costs with quadratic guards."""

from math import isqrt


def _combine(op, p, q):
    # Coefficients are in ascending order, including the constant term.
    if len(p) == len(q) == 1:
        a, b = p[0], q[0]
        value = a * b if op == "*" else a + b if op == "+" else a - b
        return (value,)
    if op != "*":
        if op == "-":
            q = tuple(-v for v in q)
        if len(p) < len(q):
            p, q = q, p
        if len(q) == 1:
            return (p[0] + q[0],) + p[1:]
        result = list(p)
        for i, v in enumerate(q):
            result[i] += v
        return tuple(result)

    if len(p) > len(q):
        p, q = q, p
    if len(p) == 1:
        k = p[0]
        if not k:
            return (0,)
        return q if k == 1 else tuple(k * v for v in q)
    if p == (0, 1):
        return (0,) + q
    result = [0] * (len(p) + len(q) - 1)
    for i, u in enumerate(p):
        if u:
            for j, v in enumerate(q):
                result[i + j] += u * v
    return tuple(result)


def _emit(out, node, lo, hi):
    value = _parts(node, lo, hi)
    if type(value) is tuple:
        out.append((hi, value))
    else:
        out.extend(value)


def _branch(node, lo, hi):
    _, op, a, b, c, yes, no = node
    # Reduce to equality or <= 0, with positive leading coefficient.
    equal = op == "==" or op == "!="
    if op in (">", ">=", "!="):
        yes, no = no, yes
    if op == "<" or op == ">=":
        c += 1
    if not a and not b:
        active = c == 0 if equal else c <= 0
        return _parts(yes if active else no, lo, hi)
    if a < 0 or (not a and b < 0):
        a, b, c = -a, -b, -c
        if not equal:
            # For integer q the complement of q <= 0 is 1 - q <= 0.
            c += 1
            yes, no = no, yes

    if not a:
        root, remainder = divmod(-c, b)
        if equal and remainder:
            return _parts(no, lo, hi)
        spans = ((root if equal else lo, root + 1),)
    else:
        discriminant = b * b - 4 * a * c
        if discriminant < 0:
            return _parts(no, lo, hi)
        radius = isqrt(discriminant)
        scale = 2 * a
        if equal:
            if radius * radius != discriminant:
                return _parts(no, lo, hi)
            spans = []
            for numerator in (-b - radius, -b + radius):
                x, remainder = divmod(numerator, scale)
                if not remainder:
                    spans.append((x, x + 1))
        else:
            # |2*a*x + b| <= floor(sqrt(discriminant)).
            spans = ((-((b + radius) // scale), (radius - b) // scale + 1),)

    out = []
    for start, end in spans:
        start = max(lo, start)
        end = min(hi, end)
        if start >= end:
            continue
        if not out and start == lo and end == hi:
            return _parts(yes, lo, hi)
        if lo < start:
            _emit(out, no, lo, start)
        _emit(out, yes, start, end)
        lo = end
    if not out:
        return _parts(no, lo, hi)
    if lo < hi:
        _emit(out, no, lo, hi)
    return out


def _parts(node, lo, hi):
    # A tuple is one polynomial. Only a split requires a list of pieces,
    # each carrying its exclusive end and its complete polynomial.
    if type(node) is int:
        return (node,)
    if node == "x":
        return (lo,) if hi - lo == 1 else (0, 1)
    op = node[0]
    if op == "if":
        return _branch(node, lo, hi)
    left = _parts(node[1], lo, hi)
    right = _parts(node[2], lo, hi)
    if type(left) is tuple:
        if type(right) is tuple:
            return _combine(op, left, right)
        return [(stop, _combine(op, left, q)) for stop, q in right]
    if type(right) is tuple:
        return [(stop, _combine(op, p, right)) for stop, p in left]

    out = []
    i = j = 0
    while True:
        a, p = left[i]
        b, q = right[j]
        stop = a if a < b else b
        out.append((stop, _combine(op, p, q)))
        if stop == hi:
            return out
        if a == stop:
            i += 1
        if b == stop:
            j += 1


def _prefix(n, p):
    # Sums of x**k for 0 <= x < n through degree eight.
    u = n * (n - 1)
    t = u // 2
    v = t * (2 * n - 1)
    value = n * p[0] + t * p[1] + v * p[2] // 3
    if len(p) > 3:
        square = t * t
        value += square * p[3]
        if len(p) > 4:
            value += v * (3 * u - 1) * p[4] // 15
        if len(p) > 5:
            value += square * (2 * u - 1) * p[5] // 3
        if len(p) > 6:
            value += v * (3 * u * (u - 1) + 1) * p[6] // 21
        if len(p) > 7:
            value += square * (u * (3 * u - 4) + 2) * p[7] // 6
        if len(p) > 8:
            value += v * (u * (5 * u * (u - 2) + 9) - 3) * p[8] // 45
    return value


def solve(n, expr):
    """Return the exact sum for a valid expression over range(n)."""
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if expr == "x":
        return n * (n - 1) // 2

    # Independent summands need no common partition. Pull literal factors
    # outside the sum before building any polynomial coefficients.
    op = expr[0]
    if op == "+":
        return solve(n, expr[1]) + solve(n, expr[2])
    if op == "-":
        return solve(n, expr[1]) - solve(n, expr[2])
    if op == "*":
        if type(expr[1]) is int:
            return expr[1] * solve(n, expr[2]) if expr[1] else 0
        if type(expr[2]) is int:
            return expr[2] * solve(n, expr[1]) if expr[2] else 0

    pieces = _parts(expr, 0, n)
    if type(pieces) is tuple:
        if len(pieces) == 1:
            return n * pieces[0]
        if len(pieces) == 2:
            return n * pieces[0] + n * (n - 1) // 2 * pieces[1]
        return _prefix(n, pieces)

    total = lo = 0
    for hi, p in pieces:
        if len(p) == 1:
            total += (hi - lo) * p[0]
        elif len(p) == 2:
            total += (hi - lo) * (2 * p[0] + (hi + lo - 1) * p[1]) // 2
        else:
            total += _prefix(hi, p) - _prefix(lo, p)
        lo = hi
    return total
