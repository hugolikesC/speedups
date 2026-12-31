"""Exact conditional totals on at most sixteen positions."""

from itertools import compress
from operator import add, mul, not_, sub


def _run(node, xs, total):
    """Return an integer sum or a stream of values in xs order."""
    if type(node) is int:
        return node * len(xs) if total else (node,) * len(xs)
    if node == "x":
        return sum(xs) if total else xs

    op = node[0]
    if op != "if":
        left, right = node[1], node[2]
        if total:
            if op == "+":
                return _run(left, xs, True) + _run(right, xs, True)
            if op == "-":
                return _run(left, xs, True) - _run(right, xs, True)
            if type(left) is int:
                return left * _run(right, xs, True) if left else 0
            if type(right) is int:
                return right * _run(left, xs, True) if right else 0
            if len(xs) == 1:
                return _run(left, xs, True) * _run(right, xs, True)
        fn = mul if op == "*" else add if op == "+" else sub
        values = map(fn, _run(left, xs, False), _run(right, xs, False))
        return sum(values) if total else values

    _, test, a, b, c, yes, no = node
    # Swap complementary arms, leaving equality and two lower comparisons.
    if test in ("!=", ">", ">="):
        yes, no = no, yes
    equality = test in ("==", "!=")
    limit = (test in ("<=", ">")) - c
    if len(xs) == 1 or not (a or b):
        x = xs[0]
        v = (a * x + b) * x
        hit = v == limit if equality else v < limit
        return _run(yes if hit else no, xs, total)
    if equality:
        mask = [(a * x + b) * x == limit for x in xs]
    elif not a:
        mask = [b * x < limit for x in xs]
    else:
        mask = [(a * x + b) * x < limit for x in xs]

    hits = mask.count(True)
    if not hits:
        return _run(no, xs, total)
    if hits == len(xs):
        return _run(yes, xs, total)
    if not total and type(yes) is int and type(no) is int:
        return map((no, yes).__getitem__, mask)

    if type(yes) is int:
        y = yes * hits if total else (yes,) * hits
    else:
        y = _run(yes, tuple(compress(xs, mask)), total)
    if type(no) is int:
        misses = len(xs) - hits
        z = no * misses if total else (no,) * misses
    else:
        z = _run(no, tuple(compress(xs, map(not_, mask))), total)
    if total:
        return y + z
    # Only a parent needing individual values requires an ordered merge.
    yt, zt = iter(y), iter(z)
    return (next(yt if hit else zt) for hit in mask)


def solve(n, expr):
    if n == 0:
        return 0
    if type(expr) is int:
        return expr * n
    if expr == "x":
        return n * (n - 1) // 2
    xs = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15)
    return _run(expr, xs[:n], True)
