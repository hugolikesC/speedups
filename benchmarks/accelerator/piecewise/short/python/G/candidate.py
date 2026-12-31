"""A single tree traversal for totals over at most sixteen positions."""

from itertools import repeat
from operator import add, eq, ge, gt, le, lt, mul, ne, sub


def _choices(compare, a, b, c, n):
    # Opposite positions agree when the axis is the midpoint.
    length = (n + 1) // 2 if a * (n - 1) + b == 0 else n
    keep = [False] * length
    delta = a + b
    second = a + a
    # At the start of each pair c is Q(i-1) and delta is Q(i)-Q(i-1).
    for i in range(1, length, 2):
        keep[i - 1] = compare(c, 0)
        c += delta
        keep[i] = compare(c, 0)
        delta += second
        c += delta
        delta += second
    if length & 1:
        keep[-1] = compare(c, 0)
    if length < n:
        keep.extend(keep[n // 2 - 1::-1])
    return keep


def _visit(node, xs, n, total):
    if type(node) is int:
        return n * node if total else node
    if node == "x":
        return n * (n - 1) // 2 if total else xs
    op = node[0]
    if op == "if":
        _, relation, a, b, c, yes, no = node
        compare = (lt if relation == "<" else le if relation == "<=" else
                   gt if relation == ">" else ge if relation == ">=" else
                   eq if relation == "==" else ne)
        if n == 1 or (a == 0 and b == 0):
            return _visit(yes if compare(c, 0) else no, xs, n, total)
        keep = _choices(compare, a, b, c, n)
        hits = keep.count(True)
        if hits == 0 or hits == n:
            return _visit(yes if hits else no, xs, n, total)
        left = yes if type(yes) is int else _visit(yes, xs, n, False)
        right = no if type(no) is int else _visit(no, xs, n, False)
        if type(left) is int and type(right) is int:
            if total:
                return left * hits + right * (n - hits)
            return [left if option else right for option in keep]
        if type(left) is int:
            left = repeat(left)
        if type(right) is int:
            right = repeat(right)
        values = [u if option else v for option, u, v in zip(keep, left, right)]
        return sum(values) if total else values

    _, left, right = node
    # Linearity lets additions and scalar multiples avoid temporary arrays.
    if total:
        if op == "+":
            return _visit(left, xs, n, True) + _visit(right, xs, n, True)
        if op == "-":
            return _visit(left, xs, n, True) - _visit(right, xs, n, True)
        if type(left) is int:
            return left * _visit(right, xs, n, True) if left else 0
        if type(right) is int:
            return right * _visit(left, xs, n, True) if right else 0

    u = _visit(left, xs, n, False)
    if op == "*" and u == 0:
        return 0
    v = _visit(right, xs, n, False)
    combine = mul if op == "*" else add if op == "+" else sub
    if type(u) is int and type(v) is int:
        value = combine(u, v)
        return n * value if total else value
    if type(u) is int:
        u = repeat(u)
    if type(v) is int:
        v = repeat(v)
    values = map(combine, u, v)
    return sum(values) if total else list(values)


def solve(n, expr):
    if n == 0:
        return 0
    return _visit(expr, 0 if n == 1 else range(n), n, True)
