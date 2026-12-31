"""Exact totals of piecewise polynomials of degree at most eight."""

from math import isqrt


# Constant polynomials are integers. Other tuples contain ascending coefficients.
_X = (0, 1)
_REVERSE = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "==", "!=": "!="}


def _arithmetic(op, p, q):
    if type(p) is int and type(q) is int:
        if op == "*":
            return p * q
        return p + q if op == "+" else p - q

    if op == "*":
        if type(q) is int:
            p, q = q, p
        if type(p) is int:
            if not p:
                return 0
            if p == 1:
                return q
            return tuple(p * v for v in q)
        if p == _X:
            return (0,) + q
        if q == _X:
            return (0,) + p
        terms = [0] * (len(p) + len(q) - 1)
        for i, a in enumerate(p):
            if a:
                for j, b in enumerate(q):
                    terms[i + j] += a * b
        return tuple(terms)

    if type(q) is int:
        return ((p[0] + q if op == "+" else p[0] - q),) + p[1:]
    if type(p) is int:
        if op == "+":
            return (p + q[0],) + q[1:]
        return (p - q[0],) + tuple(-v for v in q[1:])
    terms = list(p)
    if len(p) < len(q):
        terms.extend([0] * (len(q) - len(p)))
    if op == "+":
        for i, v in enumerate(q):
            terms[i] += v
    else:
        for i, v in enumerate(q):
            terms[i] -= v
    while len(terms) > 1 and not terms[-1]:
        terms.pop()
    return terms[0] if len(terms) == 1 else tuple(terms)


# A list stores (exclusive end, polynomial) for consecutive nonempty intervals.
def _merge(op, left, right):
    if type(left) is not list:
        if type(right) is not list:
            return _arithmetic(op, left, right)
        return [(end, _arithmetic(op, left, p)) for end, p in right]
    if type(right) is not list:
        return [(end, _arithmetic(op, p, right)) for end, p in left]

    out = []
    i = j = 0
    while i < len(left):
        a, p = left[i]
        b, q = right[j]
        out.append((min(a, b), _arithmetic(op, p, q)))
        if a <= b:
            i += 1
        if b <= a:
            j += 1
    return out


def _append(out, expr, lo, hi):
    if lo < hi:
        part = _build(expr, lo, hi)
        if type(part) is list:
            out.extend(part)
        else:
            out.append((hi, part))


def _build(expr, lo, hi):
    if type(expr) is int:
        return expr
    if expr == "x":
        return lo if hi == lo + 1 else _X
    if expr[0] != "if":
        op, left, right = expr
        return _merge(op, _build(left, lo, hi), _build(right, lo, hi))

    _, rel, a, b, c, yes, no = expr
    if yes is no:
        return _build(yes, lo, hi)
    if hi == lo + 1:
        c += (a * lo + b) * lo
        a = b = 0
    if a < 0 or (not a and b < 0):
        a, b, c = -a, -b, -c
        rel = _REVERSE[rel]
    # Complementing the selector leaves only equality and lower tests.
    if rel in ("!=", ">", ">="):
        yes, no = no, yes
    equal = rel in ("==", "!=")
    strict = rel in ("<", ">=")

    if not a:
        if not b:
            match = c == 0 if equal else c <= -strict
            return _build(yes if match else no, lo, hi)
        if equal:
            start, remainder = divmod(-c, b)
            if remainder:
                return _build(no, lo, hi)
            stop = start + 1
        else:
            start, stop = lo, (-c - strict) // b + 1
    else:
        # 4a times the test polynomial equals (2ax+b)^2 minus the discriminant.
        # Subtract one from the maximum allowed square for strict inequality.
        disc = b * b - 4 * a * c - strict
        if disc < 0:
            return _build(no, lo, hi)
        root = isqrt(disc)
        scale = 2 * a
        if equal:
            if root * root != disc:
                return _build(no, lo, hi)
            left, rem_l = divmod(-b - root, scale)
            right, rem_r = divmod(-b + root, scale)
            hit_l = not rem_l and lo <= left < hi
            hit_r = not rem_r and lo <= right < hi
            if hit_l and hit_r and left != right:
                out = []
                _append(out, no, lo, left)
                _append(out, yes, left, left + 1)
                _append(out, no, left + 1, right)
                _append(out, yes, right, right + 1)
                _append(out, no, right + 1, hi)
                return out
            if not (hit_l or hit_r):
                return _build(no, lo, hi)
            start = left if hit_l else right
            stop = start + 1
        else:
            start = -((b + root) // scale)
            stop = (root - b) // scale + 1

    if stop <= lo or start >= hi or start >= stop:
        return _build(no, lo, hi)
    if start <= lo and stop >= hi:
        return _build(yes, lo, hi)
    out = []
    _append(out, no, lo, start)
    _append(out, yes, max(start, lo), min(stop, hi))
    _append(out, no, stop, hi)
    return out


def _prefix(p, n):
    """Sum p over 0 through n-1 using integer power sums."""
    h = n * (n - 1) // 2
    s = p[0] * n + p[1] * h
    size = len(p)
    if size == 2:
        return s
    square_sum = h * (2 * n - 1) // 3
    s += p[2] * square_sum
    if size == 3:
        return s
    h2 = h * h
    s += p[3] * h2
    if size >= 5:
        s += p[4] * (square_sum * (6 * h - 1) // 5)
    if size >= 6:
        s += p[5] * (h2 * (4 * h - 1) // 3)
    if size >= 7:
        s += p[6] * (square_sum * (12 * h2 - 6 * h + 1) // 7)
    if size >= 8:
        s += p[7] * (h2 * (6 * h2 - 4 * h + 1) // 3)
    if size == 9:
        s += p[8] * (square_sum * (40 * h2 * (h - 1) + 18 * h - 3) // 15)
    return s


def solve(n, expr):
    """Return the exact signed total on [0, n) for a valid expression."""
    if not n:
        return 0
    parts = _build(expr, 0, n)
    if type(parts) is int:
        return n * parts
    if type(parts) is tuple:
        return _prefix(parts, n)
    total = start = 0
    for end, p in parts:
        if type(p) is int:
            total += p * (end - start)
        elif len(p) == 2:
            total += (end - start) * (2 * p[0] + p[1] * (start + end - 1)) // 2
        else:
            total += _prefix(p, end)
            if start:
                total -= _prefix(p, start)
        start = end
    return total
