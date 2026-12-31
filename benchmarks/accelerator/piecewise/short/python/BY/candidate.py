"""Evaluate a valid cost tree on zero to sixteen integer positions."""

from itertools import repeat
from operator import add, mul, sub


def _visit(node, xs, total):
    # In a product, an integer denotes one value shared by all positions.
    # In a sum, an integer denotes the final subtotal for this domain.
    if type(node) is int:
        return node * len(xs) if total else node
    if node == "x":
        if total:
            return sum(xs)
        return xs[0] if len(xs) == 1 else xs

    op = node[0]
    if op == "if":
        _, test, a, b, c, yes, no = node
        if yes is no:
            return _visit(yes, xs, total)
        # Normalize once to equality or an inclusive upper bound.
        if test in (">", ">=", "!="):
            yes, no = no, yes
        equal = test in ("==", "!=")
        limit = -c - (test in ("<", ">="))
        size = len(xs)
        if size == 1 or (a == 0 and b == 0):
            x = xs[0]
            value = (a * x + b) * x
            match = value == limit if equal else value <= limit
            return _visit(yes if match else no, xs, total)

        if equal:
            mask = [(a * x + b) * x == limit for x in xs]
        else:
            mask = [(a * x + b) * x <= limit for x in xs]
        hits = sum(mask)
        if hits == 0 or hits == size:
            return _visit(yes if hits else no, xs, total)
        # Only nonliteral children need a list of their selected positions.
        if type(yes) is int:
            y = yes * hits if total else yes
        else:
            y = _visit(yes, [x for x, hit in zip(xs, mask) if hit], total)
        if type(no) is int:
            z = no * (size - hits) if total else no
        else:
            z = _visit(no, [x for x, hit in zip(xs, mask) if not hit], total)
        if total:
            return y + z
        if type(y) is int and type(z) is int:
            return y if y == z else [y if hit else z for hit in mask]
        yi = repeat(y) if type(y) is int else iter(y)
        zi = repeat(z) if type(z) is int else iter(z)
        return [next(yi) if hit else next(zi) for hit in mask]

    _, left, right = node
    if total and op != "*":
        p = _visit(left, xs, True)
        q = _visit(right, xs, True)
        return p + q if op == "+" else p - q

    if op == "*" and type(right) is int:
        left, right = right, left
    p = left if type(left) is int else _visit(left, xs, False)
    if op == "*" and type(p) is int:
        if not p:
            return 0
        if total:
            return p * _visit(right, xs, True)
        if p == 1:
            return _visit(right, xs, False)
    q = right if type(right) is int else _visit(right, xs, False)
    combine = mul if op == "*" else add if op == "+" else sub
    if type(p) is int:
        if type(q) is int:
            return combine(p, q)
        p = repeat(p)
    elif type(q) is int:
        if op == "*":
            if not q:
                return 0
            if total:
                return q * sum(p)
            if q == 1:
                return p
        q = repeat(q)
    values = map(combine, p, q)
    return sum(values) if total else list(values)


def solve(n, expr):
    return _visit(expr, range(n), True) if n else 0
