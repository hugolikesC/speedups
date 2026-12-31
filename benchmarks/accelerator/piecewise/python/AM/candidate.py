"""Exact totals for piecewise polynomial costs on nonnegative indices."""


def _point(e, x):
    if type(e) is int:
        return e
    if e == "x":
        return x
    op = e[0]
    if op == "if":
        _, rel, a, b, c, yes, no = e
        v = (a * x + b) * x + c
        if v < 0:
            take = rel in ("<", "<=", "!=")
        elif v > 0:
            take = rel in (">", ">=", "!=")
        else:
            take = rel in ("==", "<=", ">=")
        return _point(yes if take else no, x)
    u, v = _point(e[1], x), _point(e[2], x)
    if op == "*":
        return u * v
    return u + v if op == "+" else u - v


def _runs(e, lo, hi):
    """Yield exclusive ends and selected subtrees for a nonempty interval."""
    _, rel, a, b, c, yes, no = e
    equality = rel in ("==", "!=")
    if equality:
        if rel == "!=":
            yes, no = no, yes
    else:
        # All inequalities reduce to p <= 0 over integers.
        if rel[0] == ">":
            a, b, c = -a, -b, -c
        if len(rel) == 1:
            c += 1
    if (a or b) < 0:
        a, b, c = -a, -b, -c
        if not equality:
            # Complementing p <= 0 gives 1 - p <= 0.
            c += 1
            yes, no = no, yes

    if not a:
        if not b:
            take = c == 0 if equality else c <= 0
            yield hi, yes if take else no
            return
        last, rem = divmod(-c, b)
        if equality and rem:
            yield hi, no
            return
        start = last if equality else lo
        end = last + 1
    else:
        disc = b * b - 4 * a * c
        if disc < 0:
            yield hi, no
            return
        if not c:
            s = abs(b)
        elif not disc:
            s = 0
        else:
            from math import isqrt
            s = isqrt(disc)
        den = 2 * a
        if equality:
            if s * s == disc:
                for num in (-b - s, -b + s):
                    root, rem = divmod(num, den)
                    if not rem and lo <= root < hi:
                        if lo < root:
                            yield root, no
                        yield root + 1, yes
                        lo = root + 1
            if lo < hi:
                yield hi, no
            return
        # (2*a*x + b)**2 <= disc, with the left side an integer square.
        start = -((b + s) // den)
        end = (s - b) // den + 1

    start, end = max(lo, start), min(hi, end)
    if start < end:
        if lo < start:
            yield start, no
        yield end, yes
        lo = end
    if lo < hi:
        yield hi, no


_X = (0, 1)


def _combine(op, p, q):
    """Coefficient vectors in increasing order of degree."""
    if op == "*":
        if len(q) < len(p):
            p, q = q, p
        if len(p) == 1:
            scale = p[0]
            if not scale:
                return p
            if scale == 1:
                return q
            return [scale * y for y in q]
        if p is _X:
            return (0, *q)
        if q is _X:
            return (0, *p)
        result = [0] * (len(p) + len(q) - 1)
        for i, x in enumerate(p):
            if x:
                for j, y in enumerate(q):
                    result[i + j] += x * y
        return result
    result = list(p) + [0] * (len(q) - len(p))
    if op == "+":
        for j, y in enumerate(q):
            result[j] += y
    else:
        for j, y in enumerate(q):
            result[j] -= y
    while len(result) > 1 and not result[-1]:
        result.pop()
    return result


def _pieces(e, lo, hi):
    """A sorted partition of [lo, hi) with one polynomial per piece."""
    if type(e) is int:
        return ((hi, (e,)),)
    if e == "x":
        return ((hi, _X),)
    op = e[0]
    result = []
    if op == "if":
        for end, branch in _runs(e, lo, hi):
            if end == lo + 1:
                result.append((end, (_point(branch, lo),)))
            else:
                result.extend(_pieces(branch, lo, end))
            lo = end
        return result
    if op == "-" and e[1] == e[2]:
        return ((hi, (0,)),)
    left = _pieces(e[1], lo, hi)
    right = left if e[1] is e[2] else _pieces(e[2], lo, hi)
    i = j = 0
    while True:
        a, p = left[i]
        b, q = right[j]
        end = a if a < b else b
        result.append((end, _combine(op, p, q)))
        if end == hi:
            return result
        if a == end:
            i += 1
        if b == end:
            j += 1


def _prefix(p, n):
    """Power sums on [0, n) for coefficient vectors of degree two to eight."""
    t = n * (n - 1) // 2
    s = t * (2 * n - 1) // 3
    total = p[0] * n + p[1] * t + p[2] * s
    size = len(p)
    if size == 3:
        return total
    u = t * t
    total += p[3] * u
    if size > 4:
        total += p[4] * (s * (6 * t - 1) // 5)
    if size > 5:
        total += p[5] * (u * (4 * t - 1) // 3)
    if size > 6:
        total += p[6] * (s * (12 * u - 6 * t + 1) // 7)
    if size > 7:
        total += p[7] * (u * (6 * u - 4 * t + 1) // 3)
    if size > 8:
        total += p[8] * (s * (40 * u * (t - 1) + 18 * t - 3) // 15)
    return total


def _total(e, lo, hi):
    length = hi - lo
    if type(e) is int:
        return e * length
    if e == "x":
        return length * (hi + lo - 1) // 2
    if length <= 3:
        total = 0
        for x in range(lo, hi):
            total += _point(e, x)
        return total
    op = e[0]
    if op == "if":
        total = 0
        for end, branch in _runs(e, lo, hi):
            total += _total(branch, lo, end)
            lo = end
        return total
    # Linearity avoids merging unrelated partitions outside products.
    _, left, right = e
    if op == "+":
        return _total(left, lo, hi) + _total(right, lo, hi)
    if op == "-":
        if left == right:
            return 0
        return _total(left, lo, hi) - _total(right, lo, hi)
    if type(left) is int:
        return left * _total(right, lo, hi) if left else 0
    if type(right) is int:
        return right * _total(left, lo, hi) if right else 0
    total = 0
    for end, p in _pieces(e, lo, hi):
        if len(p) == 1:
            total += p[0] * (end - lo)
        elif end == lo + 1:
            value = 0
            for coefficient in reversed(p):
                value = value * lo + coefficient
            total += value
        elif len(p) == 2:
            total += (end - lo) * (2 * p[0] + p[1] * (lo + end - 1)) // 2
        else:
            total += _prefix(p, end)
            if lo:
                total -= _prefix(p, lo)
        lo = end
    return total


def solve(n, expr):
    """Sum the specified cost on [0, n) with no retained plan."""
    return _total(expr, 0, n) if n else 0
