"""Evaluate a short conditional cost stream with exact integer operators."""

from itertools import repeat
from operator import add, mul, sub


def _selected(node, xs, flags, take):
    """Provide only the entries consumed from this branch."""
    if type(node) is int:
        return repeat(node)
    part = [x for x, flag in zip(xs, flags) if flag is take]
    values = _values(node, part[0] if len(part) == 1 else part)
    return repeat(values) if type(values) is int else iter(values)


def _values(node, xs):
    if type(node) is not tuple:
        return xs if node == "x" else node
    op = node[0]
    if op != "if":
        # Resolve ordinary leaves without two more interpreter calls.
        _, left, right = node
        if type(left) is not int:
            left = xs if left == "x" else _values(left, xs)
        if op == "*" and (left == 0 or right == 0):
            return 0
        if type(right) is not int:
            right = xs if right == "x" else _values(right, xs)
        fn = mul if op == "*" else add if op == "+" else sub
        if type(left) is int:
            if type(right) is int:
                return fn(left, right)
            left = repeat(left)
        elif type(right) is int:
            right = repeat(right)
        return map(fn, left, right)

    _, test, a, b, c, yes, no = node
    # Use only equality and strict less-than, swapping arms for complements.
    if test in (">=", ">", "!="):
        yes, no = no, yes
    equal = test in ("==", "!=")
    target = -c + (test in ("<=", ">"))
    if type(xs) is int or not (a or b):
        value = (a * xs + b) * xs if type(xs) is int else 0
        take = value == target if equal else value < target
        return _values(yes if take else no, xs)
    if equal:
        flags = [(a * x + b) * x == target for x in xs]
    else:
        flags = [(a * x + b) * x < target for x in xs]
    if not any(flags):
        return _values(no, xs)
    if all(flags):
        return _values(yes, xs)
    if type(yes) is int and type(no) is int:
        return map((no, yes).__getitem__, flags)
    arms = (_selected(no, xs, flags, False), _selected(yes, xs, flags, True))
    # Advance just one arm for each index, preserving the original order.
    return map(next, map(arms.__getitem__, flags))


def solve(n, expr):
    if not n:
        return 0
    result = _values(expr, 0 if n == 1 else range(n))
    return result * n if type(result) is int else sum(result)
