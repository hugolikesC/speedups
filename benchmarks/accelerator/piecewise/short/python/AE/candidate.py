"""Exact totals on a single short, validated integer expression."""

from itertools import accumulate, compress, repeat
from operator import add, eq, ge, getitem, gt, le, lt, mul, ne, not_, sub


def _comparison(op):
    if op == "<":
        return lt
    if op == "<=":
        return le
    if op == ">":
        return gt
    if op == ">=":
        return ge
    return eq if op == "==" else ne


def _stream(value, n):
    return repeat(value, n) if type(value) is int else value


def _visit(node, n, axis, total=False):
    # A child returns a broadcast integer or n values in index order.
    # A node asked for its total instead returns a single exact sum.
    if type(node) is int:
        return node * n if total else node
    if node == "x":
        return n * (n - 1) // 2 if total else axis

    op = node[0]
    if op == "if":
        _, relation, a, b, c, yes, no = node
        test = _comparison(relation)
        first = a + b
        if (n == 1 or a == b == 0 or
                c > 0 and first >= 0 and a >= 0 or
                c < 0 and first <= 0 and a <= 0):
            return _visit(yes if test(c, 0) else no, n, axis, total)

        # Q(0)=c. Successive differences start at a+b and grow by 2a.
        if a:
            delta = accumulate(repeat(a + a, n - 2), initial=first)
        else:
            delta = repeat(b, n - 1)
        choices = map(test, accumulate(delta, initial=c), repeat(0, n))
        if type(yes) is int and type(no) is int:
            if total:
                return n * no + (yes - no) * sum(choices)
            return map((no, yes).__getitem__, choices)

        flags = tuple(choices)
        count = flags.count(True)
        if count == 0 or count == n:
            return _visit(yes if count else no, n, axis, total)
        y = _visit(yes, n, axis)
        z = _visit(no, n, axis)
        if total:
            selected = count * y if type(y) is int else sum(compress(y, flags))
            if type(z) is int:
                return selected + (n - count) * z
            return selected + sum(compress(z, map(not_, flags)))
        if type(y) is int and type(z) is int:
            return map((z, y).__getitem__, flags)
        values = map(getitem, zip(_stream(z, n), _stream(y, n)), flags)
    else:
        _, left, right = node
        action = add if op == "+" else sub if op == "-" else mul
        if total:
            if op != "*":
                return action(_visit(left, n, axis, True), _visit(right, n, axis, True))
            if type(left) is int:
                return left * _visit(right, n, axis, True) if left else 0
            if type(right) is int:
                return right * _visit(left, n, axis, True) if right else 0

        p = _visit(left, n, axis)
        q = _visit(right, n, axis)
        if type(p) is int and type(q) is int:
            result = action(p, q)
            return n * result if total else result
        values = map(action, _stream(p, n), _stream(q, n))
    return sum(values) if total else values


def solve(n, expr):
    """Sum a valid tree on 0 through n-1 for 0 <= n <= 16."""
    if not n:
        return 0
    return _visit(expr, n, 0 if n == 1 else range(n), True)
