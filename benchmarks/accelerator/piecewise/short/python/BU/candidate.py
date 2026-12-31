"""Sum a valid short cost expression using scalar terms and lazy streams."""

from itertools import repeat
from operator import add, mul, sub


def _term(node, points):
    # None denotes the sole sample x = 0, making every term scalar.
    if type(node) is int:
        return node
    if node == "x":
        return 0 if points is None else points
    if node[0] == "if":
        _, test, a, b, c, yes, no = node
        if yes is no:
            return _term(yes, points)
        if test in (">=", ">", "!="):
            yes, no = no, yes
        if points is None or not (a or b):
            if test in ("<", ">="):
                hit = c < 0
            elif test in ("<=", ">"):
                hit = c <= 0
            else:
                hit = c == 0
            return _term(yes if hit else no, points)

        target = -c
        if test in ("<", ">="):
            mask = [(a * x + b) * x < target for x in points]
        elif test in ("<=", ">"):
            mask = [(a * x + b) * x <= target for x in points]
        else:
            mask = [(a * x + b) * x == target for x in points]
        if all(mask):
            return _term(yes, points)
        if not any(mask):
            return _term(no, points)
        if type(yes) is not int:
            yes = _term(yes, [x for x, hit in zip(points, mask) if hit])
        if type(no) is not int:
            no = _term(no, [x for x, hit in zip(points, mask) if not hit])
        if type(yes) is int and type(no) is int:
            if yes == no:
                return yes
            return map((no, yes).__getitem__, mask)

        # Each position advances only its selected branch's iterator.
        arms = (repeat(no) if type(no) is int else iter(no),
                repeat(yes) if type(yes) is int else iter(yes))
        return map(next, map(arms.__getitem__, mask))

    op, left, right = node
    if op == "*" and right == 0:
        return 0
    p = left if type(left) is int else _term(left, points)
    if op == "*" and p == 0:
        return 0
    q = right if type(right) is int else _term(right, points)
    if type(p) is int and type(q) is int:
        return p * q if op == "*" else p + q if op == "+" else p - q
    if op == "*":
        if q == 0:
            return 0
        if q == 1:
            return p
        if p == 1:
            return q
    elif q == 0:
        return p
    elif p == 0 and op == "+":
        return q
    fn = mul if op == "*" else add if op == "+" else sub
    return map(fn, repeat(p) if type(p) is int else p, repeat(q) if type(q) is int else q)


def solve(n, expr):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if expr == "x":
        return n * (n - 1) // 2
    if n == 1:
        return _term(expr, None)
    value = _term(expr, range(n))
    return n * value if type(value) is int else sum(value)
