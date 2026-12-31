"""Sum a valid cost expression over at most sixteen consecutive indices."""

from itertools import accumulate, repeat
from operator import add, eq, ge, getitem, gt, le, lt, mul, ne, sub


_TESTS = (lt, le, eq, ne, ge, gt)


def _choices(node, n):
    _, relation, a, b, c, _, _ = node
    test = _TESTS[("<", "<=", "==", "!=", ">=", ">").index(relation)]
    if n == 1 or not (a or b):
        return test(c, 0)
    if n == 2:
        values = (c, c + a + b)
    elif not a:
        values = range(c, c + n * b, b)
    else:
        # The first difference starts at a+b and grows by 2a.
        changes = accumulate(repeat(a + a, n - 2), initial=a + b)
        values = accumulate(changes, initial=c)
    return map(test, values, repeat(0))


def _values(node, n, x):
    # A constant stays scalar until it meets a varying stream.
    if type(node) is int:
        return node
    if type(node) is str:
        return x
    op = node[0]
    if op == "if":
        yes, no = node[5], node[6]
        choices = _choices(node, n)
        if type(choices) is bool:
            return _values(yes if choices else no, n, x)
        mask = bytes(choices)
        if 0 not in mask:
            return _values(yes, n, x)
        if 1 not in mask:
            return _values(no, n, x)
        p = _values(no, n, x)
        q = _values(yes, n, x)
        if type(p) is int and type(q) is int:
            return map((p, q).__getitem__, mask)
        if type(p) is int:
            p = repeat(p)
        if type(q) is int:
            q = repeat(q)
        return map(getitem, zip(p, q), mask)

    left = _values(node[1], n, x)
    if op == "*" and left == 0:
        return 0
    right = _values(node[2], n, x)
    combine = mul if op == "*" else add if op == "+" else sub
    if type(left) is int:
        if type(right) is int:
            return combine(left, right)
        left = repeat(left)
    elif type(right) is int:
        if op == "*" and not right:
            return 0
        right = repeat(right)
    return map(combine, left, right)


def solve(n, expr):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if type(expr) is str:
        return n * (n - 1) // 2
    if expr[0] == "if" and type(expr[5]) is int and type(expr[6]) is int:
        # A pair of fixed charges needs just a count, with no mask.
        choices = _choices(expr, n)
        if type(choices) is bool:
            return n * (expr[5] if choices else expr[6])
        return n * expr[6] + (expr[5] - expr[6]) * sum(choices)
    result = _values(expr, n, 0 if n == 1 else range(n))
    return n * result if type(result) is int else sum(result)
