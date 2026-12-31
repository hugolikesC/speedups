"""Exact sums of integer polynomials with quadratic branch conditions."""

from math import isqrt


def _at(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    op = node[0]
    if op == "if":
        _, test, a, b, c, yes, no = node
        v = (a * x + b) * x + c
        if v == 0:
            match = test in ("<=", "==", ">=")
        elif v < 0:
            match = test in ("<", "<=", "!=")
        else:
            match = test in (">", ">=", "!=")
        return _at(yes if match else no, x)
    p, q = _at(node[1], x), _at(node[2], x)
    return p * q if op == "*" else p + q if op == "+" else p - q


def _combine(op, p, q):
    # Constants stay as ints. Other polynomials store low powers first.
    if type(p) is int and type(q) is int:
        return p * q if op == "*" else p + q if op == "+" else p - q
    if op == "*":
        if type(q) is int:
            p, q = q, p
        if type(p) is int:
            if p == 0:
                return 0
            if p == 1:
                return q
            return tuple(p * v for v in q)
        out = [0] * (len(p) + len(q) - 1)
        for i, u in enumerate(p):
            if u:
                for j, v in enumerate(q):
                    out[i + j] += u * v
        return tuple(out)

    if type(q) is int:
        offset = p[0] + q if op == "+" else p[0] - q
        return (offset,) + p[1:]
    if type(p) is int:
        if op == "+":
            return (p + q[0],) + q[1:]
        return (p - q[0],) + tuple(-v for v in q[1:])
    out = list(p)
    if len(q) > len(p):
        out.extend([0] * (len(q) - len(p)))
    sign = 1 if op == "+" else -1
    for i, v in enumerate(q):
        out[i] += sign * v
    return tuple(out)


def _emit(out, node, lo, hi):
    if lo == hi:
        return
    if hi - lo == 1:
        out.append((hi, _at(node, lo)))
        return
    value = _build(node, lo, hi)
    if type(value) is list:
        out.extend(value)
    else:
        out.append((hi, value))


def _branch(node, lo, hi, summing=False):
    # Only a parent product needs a piecewise description of its children.
    visit = _integral if summing else _build
    _, test, a, b, c, yes, no = node
    if test == "==" or test == "!=":
        if test == "!=":
            yes, no = no, yes
        if a == 0:
            if b == 0:
                return visit(yes if c == 0 else no, lo, hi)
            x, remainder = divmod(-c, b)
            if remainder or x < lo or x >= hi:
                return visit(no, lo, hi)
            roots = (x,)
        else:
            delta = b * b - 4 * a * c
            if delta < 0:
                return visit(no, lo, hi)
            s = isqrt(delta)
            if s * s != delta:
                return visit(no, lo, hi)
            # Both numerators can coincide. Reject nonintegral roots before
            # constructing any spans, and visit a repeated root only once.
            roots = []
            for top in ((-b - s, -b + s) if s else (-b,)):
                x, remainder = divmod(top, 2 * a)
                if not remainder and lo <= x < hi:
                    roots.append(x)
            if not roots:
                return visit(no, lo, hi)
            if a < 0:
                roots.reverse()
        if summing:
            # Sum the ordinary branch once. Replace only the root values.
            total = _integral(no, lo, hi)
            for x in roots:
                total += _at(yes, x) - _at(no, x)
            return total
        out = []
        for x in roots:
            _emit(out, no, lo, x)
            out.append((x + 1, _at(yes, x)))
            lo = x + 1
        _emit(out, no, lo, hi)
        return out

    # Normalize to Q <= 0. For integers Q < 0 means Q + 1 <= 0,
    # and the complement of Q <= 0 is 1 - Q <= 0.
    if test[0] == ">":
        a, b, c = -a, -b, -c
    if len(test) == 1:
        c += 1
    if a < 0 or (a == 0 and b < 0):
        a, b, c = -a, -b, 1 - c
        yes, no = no, yes
    if a:
        delta = b * b - 4 * a * c
        if delta < 0:
            return visit(no, lo, hi)
        s = isqrt(delta)
        # -s <= 2*a*x + b <= s, with inclusive integer endpoints.
        first = max(lo, -((s + b) // (2 * a)))
        end = min(hi, (s - b) // (2 * a) + 1)
    elif b:
        first = lo
        end = min(hi, (-c) // b + 1)
    else:
        return visit(yes if c <= 0 else no, lo, hi)
    if first >= end:
        return visit(no, lo, hi)
    if first == lo and end == hi:
        return visit(yes, lo, hi)
    if summing:
        total = _integral(yes, first, end)
        if lo < first:
            total += _integral(no, lo, first)
        if end < hi:
            total += _integral(no, end, hi)
        return total
    out = []
    _emit(out, no, lo, first)
    _emit(out, yes, first, end)
    _emit(out, no, end, hi)
    return out


def _build(node, lo, hi):
    # A list holds (exclusive end, polynomial) pairs. One polynomial
    # over the entire interval needs no list or endpoints.
    if type(node) is int:
        return node
    if node == "x":
        return (0, 1)
    op = node[0]
    if op == "if":
        return _branch(node, lo, hi)
    left = _build(node[1], lo, hi)
    if op == "*" and left == 0:
        return 0
    right = _build(node[2], lo, hi)
    if op == "*" and right == 0:
        return 0
    if type(left) is not list:
        if type(right) is not list:
            return _combine(op, left, right)
        return [(end, _combine(op, left, p)) for end, p in right]
    if type(right) is not list:
        return [(end, _combine(op, p, right)) for end, p in left]

    # A shared endpoint closes one piece, advancing both children.
    out = []
    it, jt = iter(left), iter(right)
    i, p = next(it)
    j, q = next(jt)
    while True:
        end = i if i < j else j
        out.append((end, _combine(op, p, q)))
        if end == hi:
            return out
        if end == i:
            i, p = next(it)
        if end == j:
            j, q = next(jt)


def _prefix(p, n):
    # Exact power sums of 0 through n-1, expressed using the triangular sum.
    t = n * (n - 1) // 2
    squares = t * (2 * n - 1) // 3
    total = n * p[0] + t * p[1] + squares * p[2]
    size = len(p)
    if size > 3:
        cubes = t * t
        total += p[3] * cubes
        if size > 4:
            total += p[4] * squares * (6 * t - 1) // 5
        if size > 5:
            total += p[5] * cubes * (4 * t - 1) // 3
        if size > 6:
            total += p[6] * squares * (12 * cubes - 6 * t + 1) // 7
        if size > 7:
            total += p[7] * cubes * (6 * cubes - 4 * t + 1) // 3
        if size > 8:
            total += p[8] * squares * (40 * cubes * (t - 1) + 18 * t - 3) // 15
    return total


def _sum(p, lo, hi):
    if type(p) is int:
        return (hi - lo) * p
    if len(p) == 2:
        return (hi - lo) * (2 * p[0] + (lo + hi - 1) * p[1]) // 2
    return _prefix(p, hi) - (_prefix(p, lo) if lo else 0)


def _integral(expr, lo, hi):
    if type(expr) is int:
        return (hi - lo) * expr
    if expr == "x":
        return (hi - lo) * (lo + hi - 1) // 2
    if hi - lo == 1:
        return _at(expr, lo)
    if expr[0] == "if":
        return _branch(expr, lo, hi, True)
    op, left, right = expr
    # Linearity avoids constructing a union of unrelated breakpoints.
    if op == "+":
        return _integral(left, lo, hi) + _integral(right, lo, hi)
    if op == "-":
        return _integral(left, lo, hi) - _integral(right, lo, hi)
    if type(left) is int:
        return left * _integral(right, lo, hi) if left else 0
    if type(right) is int:
        return right * _integral(left, lo, hi) if right else 0
    pieces = _build(expr, lo, hi)
    if type(pieces) is not list:
        return _sum(pieces, lo, hi)
    total = 0
    start = lo
    for end, poly in pieces:
        total += _sum(poly, start, end)
        start = end
    return total


def _solve(n, expr):
    return _integral(expr, 0, n) if n else 0


_COMPARISONS = ("<", "<=", "==", "!=", ">=", ">")


def _validate(n, expr):
    if type(n) is not int:
        raise TypeError("length must be a plain integer")
    if not 0 <= n <= 10**15:
        raise ValueError("length must be between zero and 10**15")
    count = 0

    def visit(node, depth):
        nonlocal count
        count += 1
        if depth > 24 or count > 95:
            raise ValueError("expression exceeds depth 24 or 95 nodes")
        if type(node) is int:
            if abs(node) > 10**6:
                raise ValueError("integer leaf exceeds one million in magnitude")
            return 0
        if type(node) is str and node == "x":
            return 1
        if type(node) is not tuple:
            raise TypeError("expected an integer, 'x' or a plain tuple")
        if not node or type(node[0]) is not str:
            raise ValueError("expected an operator")
        op = node[0]
        if op == "if":
            if len(node) != 7 or type(node[1]) is not str or node[1] not in _COMPARISONS:
                raise ValueError("invalid conditional")
            for v in node[2:5]:
                if type(v) is not int:
                    raise TypeError("coefficients must be plain integers")
                if abs(v) > 10**30:
                    raise ValueError("coefficient magnitude exceeds 10**30")
        elif len(node) != 3 or op not in ("+", "-", "*"):
            raise ValueError("expected a binary +, - or *")
        a = visit(node[-2], depth + 1)
        b = visit(node[-1], depth + 1)
        degree = a + b if op == "*" else max(a, b)
        if degree > 8:
            raise ValueError("polynomial degree exceeds eight")
        return degree

    visit(expr, 1)


def piecewise_sum(n, expr):
    """Sum the given integer expression at indices 0 through n-1."""
    _validate(n, expr)
    return _solve(n, expr)


def conditional_sum(source, params):
    """Read a bounded sum with quadratic conditions and return its exact total."""
    from ._conditional import read
    return _solve(*read(source, params))
