"""Exact one-call totals on valid cost trees for zero through sixteen terms."""


def _matches(test, c):
    if c < 0:
        return test in ("<", "<=", "!=")
    if c > 0:
        return test in (">", ">=", "!=")
    return test in ("==", "<=", ">=")


def _zero(t):
    # Only the constant coefficient matters at x = 0.
    while type(t) is tuple:
        if t[0] == "if":
            _, test, _, _, c, yes, no = t
            t = yes if _matches(test, c) else no
        else:
            op, left, right = t
            a = _zero(left)
            if op == "*":
                return a * _zero(right) if a else 0
            return a + _zero(right) if op == "+" else a - _zero(right)
    return 0 if t == "x" else t


def _branch(t, xs, total):
    _, test, a, b, c, yes, no = t
    if yes is no:
        return _fold(yes, xs, total)
    if not a and not b:
        return _fold(yes if _matches(test, c) else no, xs, total)
    limit = -c
    if test == ">":
        take = [(a*x + b)*x > limit for x in xs]
    elif test == "<":
        take = [(a*x + b)*x < limit for x in xs]
    elif test == "<=":
        take = [(a*x + b)*x <= limit for x in xs]
    elif test == ">=":
        take = [(a*x + b)*x >= limit for x in xs]
    elif test == "==":
        take = [(a*x + b)*x == limit for x in xs]
    else:
        take = [(a*x + b)*x != limit for x in xs]

    if type(yes) is int and type(no) is int:
        if total:
            return len(xs) * no + sum(take) * (yes - no)
        return [yes if ok else no for ok in take]
    hits = sum(take)
    misses = len(xs) - hits
    if not hits or not misses:
        return _fold(yes if hits else no, xs, total)
    if total:
        # A total can discard row order, so each arm sees just its own indices.
        p = (hits * yes if type(yes) is int else
             _fold(yes, [x for x, ok in zip(xs, take) if ok], True))
        q = (misses * no if type(no) is int else
             _fold(no, [x for x, ok in zip(xs, take) if not ok], True))
        return p + q
    # A product needs both factors aligned on the original indices.
    p = _fold(yes, xs, False)
    q = _fold(no, xs, False)
    return [u if ok else v for ok, u, v in zip(take, p, q)]


def _fold(t, xs, total):
    """Return the sum over xs, or the ordered values for a parent product."""
    if type(t) is int:
        return len(xs) * t if total else [t] * len(xs)
    if t == "x":
        return sum(xs) if total else xs
    op = t[0]
    if op == "if":
        return _branch(t, xs, total)

    left, right = t[1], t[2]
    if op == "*":
        if type(right) is int:
            left, right = right, left
        if type(left) is int:
            if not left:
                return 0 if total else [0] * len(xs)
            if total:
                if type(right) is int:
                    return left * right * len(xs)
                if right == "x":
                    return left * sum(xs)
                if right[0] == "if":
                    return left * _branch(right, xs, True)
                return left * _fold(right, xs, True)
            return [left * v for v in _fold(right, xs, False)]
        if left == "x" and right == "x":
            if total:
                return sum(x*x for x in xs)
            return [x*x for x in xs]
        pairs = zip(_fold(left, xs, False), _fold(right, xs, False))
        if total:
            return sum(u*v for u, v in pairs)
        return [u*v for u, v in pairs]

    a = _fold(left, xs, total)
    b = _fold(right, xs, total)
    if total:
        return a + b if op == "+" else a - b
    if op == "+":
        return [u + v for u, v in zip(a, b)]
    return [u - v for u, v in zip(a, b)]


def solve(n, expr):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if expr == "x":
        return n * (n - 1) // 2
    if n == 1:
        return _zero(expr)
    return _fold(expr, range(n), True)
