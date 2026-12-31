"""Exact conditional totals for intervals of at most sixteen indices."""

from itertools import chain, repeat
from operator import add, mul, sub


def _branch(node, lo, hi, total):
    _, test, a, b, c, yes, no = node
    # Normalize to equality or a nonpositive test on integers.
    if test in (">", ">=", "!="):
        yes, no = no, yes
    if test in ("<", ">="):
        c += 1
    zero = test in ("==", "!=")

    q = (a * lo + b) * lo + c if lo else c
    end = hi - 1
    if end == lo or not (a or b):
        chosen = q == 0 if zero else q <= 0
        return _visit(yes if chosen else no, lo, hi, total)

    other = (a * end + b) * end + c
    low, high = (q, other) if q <= other else (other, q)
    # With like signs the quadratic is monotone on nonnegative indices.
    # Otherwise the nearest integer to its vertex is the only extra
    # extremum needed, including when two neighbours tie.
    if (a > 0 and b < 0) or (a < 0 and b > 0):
        turn = (a - b) // (2 * a)
        if lo < turn < end:
            value = (a * turn + b) * turn + c
            if a > 0:
                low = value
            else:
                high = value
    if low > 0 or (zero and high < 0):
        return _visit(no, lo, hi, total)
    if high <= 0 and (not zero or low == 0):
        return _visit(yes, lo, hi, total)

    # A linear inequality with opposite answers has one interior split.
    if not a and not zero:
        if b > 0:
            cut = (-c) // b + 1
        else:
            cut = -(c // b)
            yes, no = no, yes
        left = _visit(yes, lo, cut, total)
        right = _visit(no, cut, hi, total)
        return left + right if total else chain(left, right)

    # Crossing is possible. Walk the first differences and dispatch each
    # constant run once. += adds totals or extends the ordered factor list.
    step = a * (2 * lo + 1) + b
    change = 2 * a
    chosen = q == 0 if zero else q <= 0
    out = 0 if total else []
    for cut in range(lo + 1, hi + 1):
        if cut < hi:
            q += step
            step += change
            if (q == 0 if zero else q <= 0) == chosen:
                continue
        out += _visit(yes if chosen else no, lo, cut, total)
        chosen = not chosen
        lo = cut
    return out


def _visit(node, lo, hi, total):
    if type(node) is int:
        return node * (hi - lo) if total else repeat(node, hi - lo)
    if type(node) is str:
        return (hi - lo) * (lo + hi - 1) // 2 if total else range(lo, hi)
    op = node[0]
    if op == "if":
        return _branch(node, lo, hi, total)
    left, right = node[1], node[2]
    if total:
        if op == "+":
            return _visit(left, lo, hi, True) + _visit(right, lo, hi, True)
        if op == "-":
            return _visit(left, lo, hi, True) - _visit(right, lo, hi, True)
        if type(left) is int:
            return left * _visit(right, lo, hi, True) if left else 0
        if type(right) is int:
            return right * _visit(left, lo, hi, True) if right else 0
        if hi - lo == 1:
            return _visit(left, lo, hi, True) * _visit(right, lo, hi, True)
    # Two varying factors must line up by index. Map through arithmetic
    # lazily so nested operations need no intermediate arrays.
    operation = mul if op == "*" else add if op == "+" else sub
    values = map(operation, _visit(left, lo, hi, False), _visit(right, lo, hi, False))
    return sum(values) if total else values


def solve(n, expr):
    return _visit(expr, 0, n, True) if n else 0
