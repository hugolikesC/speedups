"""Exact sums of piecewise polynomials on integer intervals."""

from math import isqrt


# Constants stay plain integers. Other polynomials use ascending powers.
def _poly(op, a, b):
    if type(a) is int and type(b) is int:
        if op == "*":
            return a * b
        return a + b if op == "+" else a - b

    if op == "*":
        if type(b) is int:
            a, b = b, a
        if type(a) is int:
            if not a:
                return 0
            if a == 1:
                return b
            if len(b) == 2:
                return (a * b[0], a * b[1])
            return tuple(a * v for v in b)
        if a == (0, 1):
            return (0,) + b
        if b == (0, 1):
            return (0,) + a
        if len(a) == len(b) == 2:
            return (a[0] * b[0], a[1] * b[0] + a[0] * b[1], a[1] * b[1])
        out = [0] * (len(a) + len(b) - 1)
        for i, u in enumerate(a):
            if u:
                for j, v in enumerate(b):
                    out[i + j] += u * v
        return tuple(out)

    if type(b) is int:
        return (a[0] + b if op == "+" else a[0] - b,) + a[1:]
    if type(a) is int:
        if op == "+":
            return (b[0] + a,) + b[1:]
        return (a - b[0],) + tuple(-v for v in b[1:])
    out = list(a)
    if len(a) < len(b):
        out.extend([0] * (len(b) - len(a)))
    if op == "+":
        for i, v in enumerate(b):
            out[i] += v
    else:
        for i, v in enumerate(b):
            out[i] -= v
    while len(out) > 1 and not out[-1]:
        out.pop()
    return out[0] if len(out) == 1 else tuple(out)


def _merge(op, left, right):
    # A list records (exclusive end, polynomial) pairs on one shared domain.
    if type(left) is not list:
        if type(right) is not list:
            return _poly(op, left, right)
        return [(stop, _poly(op, left, p)) for stop, p in right]
    if type(right) is not list:
        return [(stop, _poly(op, p, right)) for stop, p in left]
    if left is right:
        return [(stop, _poly(op, p, p)) for stop, p in left]
    result = []
    i = j = 0
    while i < len(left):
        u, p = left[i]
        v, q = right[j]
        result.append((u if u < v else v, _poly(op, p, q)))
        if u <= v:
            i += 1
        if v <= u:
            j += 1
    return result


def _append(out, node, lo, hi):
    if type(node) is int:
        out.append((hi, node))
        return
    p = _pieces(node, lo, hi)
    if type(p) is list:
        out.extend(p)
    else:
        out.append((hi, p))


def _equal(a, b, c, yes, no, lo, hi):
    # Only exact integer roots can select the equality branch.
    if not a:
        if not b:
            return _pieces(no if c else yes, lo, hi)
        numerators, denominator = (-c,), b
    else:
        disc = b * b - 4 * a * c
        if disc < 0:
            return _pieces(no, lo, hi)
        root = isqrt(disc)
        if root * root != disc:
            return _pieces(no, lo, hi)
        if a < 0:
            root = -root
        numerators, denominator = (-b - root, -b + root), 2 * a

    result = []
    for numerator in numerators:
        point, rem = divmod(numerator, denominator)
        if rem or not lo <= point < hi:
            continue
        if lo < point:
            _append(result, no, lo, point)
        _append(result, yes, point, point + 1)
        lo = point + 1
    if not result:
        return _pieces(no, lo, hi)
    if lo < hi:
        _append(result, no, lo, hi)
    return result


def _pieces(node, lo, hi):
    if type(node) is int:
        return node
    if type(node) is str:
        return (0, 1)
    op = node[0]
    if op != "if":
        left, right = node[1], node[2]
        if op == "-" and left == right:
            return 0
        p = left if type(left) is int else _pieces(left, lo, hi)
        if op == "*" and (p == 0 or right == 0):
            return 0
        if type(right) is int:
            q = right
        else:
            q = p if left is right else _pieces(right, lo, hi)
        return _merge(op, p, q)

    _, relation, a, b, c, yes, no = node
    if yes == no:
        return _pieces(yes, lo, hi)
    if relation == "==":
        return _equal(a, b, c, yes, no, lo, hi)
    if relation == "!=":
        return _equal(a, b, c, no, yes, lo, hi)

    # Normalize to P <= 0. Strict negativity is P+1 <= 0 on integers.
    if relation == ">" or relation == ">=":
        yes, no = no, yes
    if relation == "<" or relation == ">=":
        c += 1
    # Complementing P <= 0 gives 1-P <= 0, including at P == 0.
    if a < 0 or (not a and b < 0):
        a, b, c = -a, -b, 1 - c
        yes, no = no, yes

    if a:
        disc = b * b - 4 * a * c
        if disc < 0:
            return _pieces(no, lo, hi)
        root = isqrt(disc)
        first = -((root + b) // (2 * a))
        stop = (root - b) // (2 * a) + 1
    elif b:
        first, stop = lo, (-c) // b + 1
    else:
        return _pieces(yes if c <= 0 else no, lo, hi)

    if first >= stop or stop <= lo or first >= hi:
        return _pieces(no, lo, hi)
    if first <= lo and stop >= hi:
        return _pieces(yes, lo, hi)
    result = []
    if lo < first:
        _append(result, no, lo, first)
        lo = first
    if stop < hi:
        _append(result, yes, lo, stop)
        _append(result, no, stop, hi)
    else:
        _append(result, yes, lo, hi)
    return result


def _prefix(p, n):
    # Faulhaber sums over 0 through n-1, sharing n(n-1) across powers.
    z = n * (n - 1)
    h = z * (2 * n - 1)
    square = z * z
    value = p[0] * n + p[1] * z // 2 + p[2] * h // 6 + p[3] * square // 4
    size = len(p)
    if size > 4:
        value += p[4] * h * (3 * z - 1) // 30
    if size > 5:
        value += p[5] * square * (2 * z - 1) // 12
    if size > 6:
        value += p[6] * h * (3 * square - 3 * z + 1) // 42
    if size > 7:
        value += p[7] * square * (3 * square - 4 * z + 2) // 24
    if size > 8:
        value += p[8] * h * (5 * square * z - 10 * square + 9 * z - 3) // 90
    return value


def _sum(p, lo, hi):
    n = hi - lo
    if type(p) is int:
        return n * p
    if len(p) == 2:
        return n * (2 * p[0] + (lo + hi - 1) * p[1]) // 2
    if len(p) == 3:
        s = lo + hi - 1
        return n * (12 * p[0] + 6 * s * p[1] + (3 * s * s + n * n - 1) * p[2]) // 12
    if n == 1:
        value = 0
        for c in reversed(p):
            value = value * lo + c
        return value
    return _prefix(p, hi) - (_prefix(p, lo) if lo else 0)


def solve(n, expr):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if type(expr) is str:
        return n * (n - 1) // 2

    # Linearity avoids partitioning independent summands against each
    # other. Stop at products of varying factors and at conditionals.
    if expr[0] != "if":
        op, a, b = expr
        if op == "+":
            return 2 * solve(n, a) if a is b else solve(n, a) + solve(n, b)
        if op == "-":
            return 0 if a == b else solve(n, a) - solve(n, b)
        if type(a) is int:
            return a * solve(n, b) if a else 0
        if type(b) is int:
            return b * solve(n, a) if b else 0

    pieces = _pieces(expr, 0, n)
    if type(pieces) is not list:
        return _sum(pieces, 0, n)
    total = start = 0
    for stop, p in pieces:
        total += _sum(p, start, stop)
        start = stop
    return total
