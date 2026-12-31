"""Exact one-shot sums for horizons of zero through sixteen ticks."""

from itertools import repeat
from operator import add, sub, mul, lt, le, eq, ne, ge, gt


def _relation(op):
    if op == "<":
        return lt
    if op == "<=":
        return le
    if op == ">":
        return gt
    if op == ">=":
        return ge
    return eq if op == "==" else ne


def _zero(node):
    if type(node) is int:
        return node
    if node == "x":
        return 0
    op = node[0]
    if op == "if":
        return _zero(node[5] if _relation(node[1])(node[4], 0) else node[6])
    a = _zero(node[1])
    if op == "*":
        return a * _zero(node[2]) if a else 0
    return a + _zero(node[2]) if op == "+" else a - _zero(node[2])


def _values(node, xs):
    if type(node) is int:
        return repeat(node, len(xs))
    if node == "x":
        return xs

    op = node[0]
    if op == "if":
        _, rel, a, b, c, yes, no = node
        test = _relation(rel)
        if type(yes) is int and type(no) is int:
            return [yes if test((a*x + b)*x + c, 0) else no for x in xs]
        flags = [test((a*x + b)*x + c, 0) for x in xs]
        if all(flags):
            return _values(yes, xs)
        if not any(flags):
            return _values(no, xs)
        # Keep the actual indices when a nested predicate sees only a subset.
        take = iter(_values(yes, [x for x, ok in zip(xs, flags) if ok]))
        skip = iter(_values(no, [x for x, ok in zip(xs, flags) if not ok]))
        return [next(take) if ok else next(skip) for ok in flags]

    _, left, right = node
    if op == "*" and type(left) is tuple and type(right) is tuple:
        if left[0] == right[0] == "if":
            _, rel, a, b, c, u, v = left
            _, other, d, e, f, s, t = right
            constants = type(u) is type(v) is type(s) is type(t) is int
            if a == d and b == e and c == f:
                if rel != other and (rel, other) in (
                    ("<", ">="), (">=", "<"), ("<=", ">"),
                    (">", "<="), ("==", "!="), ("!=", "=="),
                ):
                    s, t, other = t, s, rel
                if rel == other:
                    # Both factors choose the same side for every index.
                    if not constants:
                        return _values(("if", rel, a, b, c, ("*", u, s), ("*", v, t)), xs)
                    test = _relation(rel)
                    yes, no = u*s, v*t
                    return [yes if test((a*x + b)*x + c, 0) else no for x in xs]
            if constants:
                test, test2 = _relation(rel), _relation(other)
                if v == 0:
                    high, low = u*s, u*t
                    return [(high if test2((d*x + e)*x + f, 0) else low)
                            if test((a*x + b)*x + c, 0) else 0 for x in xs]
                return [(u if test((a*x + b)*x + c, 0) else v) *
                        (s if test2((d*x + e)*x + f, 0) else t) for x in xs]

    combine = mul if op == "*" else add if op == "+" else sub
    return map(combine, _values(left, xs), _values(right, xs))


def solve(n, expr):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if expr == "x":
        return n * (n - 1) // 2
    if n == 1:
        return _zero(expr)
    return sum(_values(expr, range(n)))
