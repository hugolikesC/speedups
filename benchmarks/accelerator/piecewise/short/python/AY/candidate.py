"""Direct evaluation of short integer cost schedules."""

from itertools import repeat
from operator import add, mul, sub


def _point(node, x):
    # Tail-select conditions. Arithmetic calls back only for nonleaves.
    while type(node) is tuple:
        op = node[0]
        if op == "if":
            _, test, a, b, c, yes, no = node
            q = (a * x + b) * x + c if x else c
            if q < 0:
                take = test in ("<", "<=", "!=")
            elif q > 0:
                take = test in (">", ">=", "!=")
            else:
                take = test in ("==", "<=", ">=")
            node = yes if take else no
            continue
        _, u, v = node
        if type(u) is not int:
            u = x if type(u) is str else _point(u, x)
        if op == "*" and not u:
            return 0
        if type(v) is not int:
            v = x if type(v) is str else _point(v, x)
        return u * v if op == "*" else u + v if op == "+" else u - v
    return node if type(node) is int else x


def _values(node, xs):
    # Only products of varying terms need corresponding position values.
    if type(node) is int:
        return repeat(node, len(xs))
    if type(node) is str:
        return xs
    op = node[0]
    if op == "if":
        return [_point(node, x) for x in xs]
    fn = mul if op == "*" else add if op == "+" else sub
    return map(fn, _values(node[1], xs), _values(node[2], xs))


def _total(node, xs):
    if type(node) is int:
        return node * len(xs)
    if type(node) is str:
        return sum(xs)
    if len(xs) == 1:
        return _point(node, xs[0])

    op = node[0]
    if op == "if":
        _, test, a, b, c, yes, no = node
        # Sorted subsets stay inside [0, h]. Bound the linear factor
        # a*x+b by its endpoints to certify strict signs without a scan.
        h = xs[-1]
        if c > 0 and c + h * (b + (a * h if a < 0 else 0)) > 0:
            return _total(yes if test in (">", ">=", "!=") else no, xs)
        if c < 0 and c + h * (b + (a * h if a > 0 else 0)) < 0:
            return _total(yes if test in ("<", "<=", "!=") else no, xs)
        zero = test in ("==", "<=", ">=")
        if not a and not b:
            return _total(yes if zero else no, xs)
        negative = test in ("<", "<=", "!=")
        positive = test in (">", ">=", "!=")
        if type(yes) is int and type(no) is int:
            count = 0
            for x in xs:
                q = (a * x + b) * x + c
                count += negative if q < 0 else positive if q else zero
            return len(xs) * no + count * (yes - no)
        hits = []
        misses = []
        for x in xs:
            q = (a * x + b) * x + c
            take = negative if q < 0 else positive if q else zero
            (hits if take else misses).append(x)
        if not misses:
            return _total(yes, xs)
        if not hits:
            return _total(no, xs)
        return _total(yes, hits) + _total(no, misses)

    _, left, right = node
    if op == "+":
        return _total(left, xs) + _total(right, xs)
    if op == "-":
        return _total(left, xs) - _total(right, xs)
    if type(left) is int:
        return left * _total(right, xs) if left else 0
    if type(right) is int:
        return right * _total(left, xs) if right else 0
    return sum(map(mul, _values(left, xs), _values(right, xs)))


def solve(n, expr):
    """Return the exact sum for a validated expression and 0 to 16 indices."""
    if not n:
        return 0
    if n == 1:
        return _point(expr, 0)
    return _total(expr, range(n))
