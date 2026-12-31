"""Evaluate a short vector of indices, reducing it early where possible."""

from itertools import repeat
from operator import add, mul, sub


def _run(node, xs, total):
    if type(node) is int:
        return node * len(xs) if total else repeat(node, len(xs))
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
        # Variable factors need matching values at each original index.
        fn = mul if op == "*" else add if op == "+" else sub
        values = map(fn, _run(left, xs, False), _run(right, xs, False))
        return sum(values) if total else values

    _, test, a, b, c, yes, no = node
    if test == "==" or test == "!=":
        if test == "!=":
            yes, no = no, yes
        bound = -c
        flags = [(a * x + b) * x == bound for x in xs]
    else:
        if test[0] == ">":
            a, b, c = -a, -b, -c
        bound = -c - (len(test) == 1)
        flags = [(a * x + b) * x <= bound for x in xs]

    hits = flags.count(True)
    if not hits or hits == len(xs):
        return _run(yes if hits else no, xs, total)
    if total:
        y = (yes * hits if type(yes) is int else
             _run(yes, [x for x, take in zip(xs, flags) if take], True))
        z = (no * (len(xs) - hits) if type(no) is int else
             _run(no, [x for x, take in zip(xs, flags) if not take], True))
        return y + z
    if type(yes) is int and type(no) is int:
        return [yes if take else no for take in flags]

    ys, ns = [], []
    for x, take in zip(xs, flags):
        (ys if take else ns).append(x)
    y = iter(_run(yes, ys, False))
    z = iter(_run(no, ns, False))
    return [next(y) if take else next(z) for take in flags]


def _zero(node):
    # At the only index of a singleton run, only the constant term matters.
    if type(node) is int:
        return node
    if node == "x":
        return 0
    op = node[0]
    if op == "if":
        test, c = node[1], node[4]
        if c == 0:
            take = test in ("==", "<=", ">=")
        elif c < 0:
            take = test in ("!=", "<", "<=")
        else:
            take = test in ("!=", ">", ">=")
        return _zero(node[5] if take else node[6])
    left, right = _zero(node[1]), _zero(node[2])
    return left * right if op == "*" else left + right if op == "+" else left - right


def solve(n, expr):
    if n < 2:
        return _zero(expr) if n else 0
    return _run(expr, range(n), True)
