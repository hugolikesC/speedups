"""One-call totals on up to sixteen integer positions."""

from itertools import repeat
from math import isqrt
from operator import add, mul, sub


def _point(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    op = node[0]
    if op == "if":
        _, test, a, b, c, yes, no = node
        v = (a * x + b) * x + c if x else c
        if v < 0:
            match = test in ("<", "<=", "!=")
        elif v > 0:
            match = test in (">", ">=", "!=")
        else:
            match = test in ("<=", ">=", "==")
        return _point(yes if match else no, x)
    left = _point(node[1], x)
    right = _point(node[2], x)
    return left * right if op == "*" else left + right if op == "+" else left - right


def _flat(n, test, a, b, c, yes, no):
    if test == "==" or test == "!=":
        # On these short inputs a single count also handles double roots.
        hits = [(a * x + b) * x for x in range(n)].count(-c)
        if test == "!=":
            hits = n - hits
    else:
        # Normalize to an upward quadratic or increasing line <= 0.
        if test[0] == ">":
            a, b, c = -a, -b, -c
        if len(test) == 1:
            c += 1
        if a < 0 or (not a and b < 0):
            a, b, c = -a, -b, 1 - c
            yes, no = no, yes
        if a:
            delta = b * b - 4 * a * c
            if delta < 0:
                return n * no
            radius = isqrt(delta)
            lo = -((radius + b) // (2 * a))
            hi = (radius - b) // (2 * a) + 1
            if lo < 0:
                lo = 0
        elif b:
            lo, hi = 0, (-c) // b + 1
        else:
            return n * (yes if c <= 0 else no)
        if hi > n:
            hi = n
        if hi <= lo:
            return n * no
        hits = hi - lo
    return hits * yes + (n - hits) * no


def _visit(node, xs, total):
    n = len(xs)
    if type(node) is int:
        return node * n if total else repeat(node, n)
    if node == "x":
        return sum(xs) if total else xs
    if total and n == 1:
        return _point(node, xs[0])
    op = node[0]
    if op == "if":
        _, test, a, b, c, yes, no = node
        if total and type(yes) is int and type(no) is int and type(xs) is range:
            return _flat(n, test, a, b, c, yes, no)
        if test in (">=", "<=", "!="):
            yes, no = no, yes
        target = -c
        if test == "<" or test == ">=":
            flags = [(a * x + b) * x < target for x in xs]
        elif test == ">" or test == "<=":
            flags = [(a * x + b) * x > target for x in xs]
        else:
            flags = [(a * x + b) * x == target for x in xs]
        hits = flags.count(True)
        if not hits or hits == n:
            return _visit(yes if hits else no, xs, total)
        if total:
            p = yes * hits if type(yes) is int else _visit(
                yes, [x for x, match in zip(xs, flags) if match], True)
            q = no * (n - hits) if type(no) is int else _visit(
                no, [x for x, match in zip(xs, flags) if not match], True)
            return p + q
        if type(yes) is int and type(no) is int:
            return [yes if match else no for match in flags]
        return [y if match else z for match, y, z in
                zip(flags, _visit(yes, xs, False), _visit(no, xs, False))]

    left, right = node[1], node[2]
    if total:
        if op == "+":
            return _visit(left, xs, True) + _visit(right, xs, True)
        if op == "-":
            return _visit(left, xs, True) - _visit(right, xs, True)
        if type(left) is int:
            return left * _visit(right, xs, True) if left else 0
        if type(right) is int:
            return right * _visit(left, xs, True) if right else 0
    combine = mul if op == "*" else add if op == "+" else sub
    values = map(combine, _visit(left, xs, False), _visit(right, xs, False))
    return sum(values) if total else values


def solve(n, expr):
    if n < 2:
        return _point(expr, 0) if n else 0
    return _visit(expr, range(n), True)
