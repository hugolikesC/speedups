"""Evaluate short conditional sums with one live bit per index."""

from math import isqrt
from operator import add, mul, sub


def _below(stop):
    # Coefficients can put a boundary arbitrarily far beyond this mask.
    if stop <= 0:
        return 0
    if stop >= 16:
        return 65535
    return (1 << stop) - 1


def _selected(node, live):
    _, test, a, b, c, _, _ = node
    if live & (live - 1) == 0:
        x = live.bit_length() - 1
        y = (a * x + b) * x + c
        if y < 0:
            return live if test in ("<", "<=", "!=") else 0
        if y > 0:
            return live if test in (">", ">=", "!=") else 0
        return live if test in ("==", "<=", ">=") else 0

    if test in ("==", "!="):
        hits = 0
        if a:
            delta = b*b - 4*a*c
            if delta >= 0:
                s = isqrt(delta)
                if s*s == delta:
                    for top in (-b - s, -b + s):
                        x, rem = divmod(top, 2*a)
                        if not rem and 0 <= x < 16:
                            hits |= 1 << x
        elif b:
            x, rem = divmod(-c, b)
            if not rem and 0 <= x < 16:
                hits = 1 << x
        elif c == 0:
            hits = live
        hits &= live
        return hits if test == "==" else live ^ hits

    # Normalize to <= 0. The integer complement is 1 - polynomial <= 0.
    if test[0] == ">":
        a, b, c = -a, -b, -c
    if len(test) == 1:
        c += 1
    invert = a < 0 or (not a and b < 0)
    if invert:
        a, b, c = -a, -b, 1 - c
    if a:
        d = b*b - 4*a*c
        hits = 0
        if d >= 0:
            s = isqrt(d)
            first = -((s + b) // (2*a))
            stop = (s - b) // (2*a) + 1
            hits = live & (_below(stop) ^ _below(first))
    elif b:
        hits = live & _below((-c) // b + 1)
    else:
        hits = live if c <= 0 else 0
    return live ^ hits if invert else hits


def _fold(node, live, vector=False):
    if type(node) is int:
        return [node] * live.bit_count() if vector else node * live.bit_count()
    if node == "x":
        stop = live.bit_length()
        if live & (live + 1) == 0:
            return list(range(stop)) if vector else stop * (stop - 1) // 2
        if vector:
            return [x for x in range(stop) if live & (1 << x)]
        # Each bit of x contributes its place value to the selected sum.
        return ((live & 0xAAAA).bit_count() + 2 * (live & 0xCCCC).bit_count()
                + 4 * (live & 0xF0F0).bit_count() + 8 * (live & 0xFF00).bit_count())

    op = node[0]
    if op == "if":
        yes = _selected(node, live)
        if not yes:
            return _fold(node[6], live, vector)
        if yes == live:
            return _fold(node[5], live, vector)
        no = live ^ yes
        y = _fold(node[5], yes, vector)
        z = _fold(node[6], no, vector)
        if not vector or yes < (no & -no):
            return y + z
        if no < (yes & -yes):
            return z + y
        # Inside a product the two factors must use the same index order.
        left, right = iter(y), iter(z)
        return [next(left if yes & (1 << x) else right)
                for x in range(live.bit_length()) if live & (1 << x)]

    left, right = node[1], node[2]
    if not vector:
        if op == "+":
            return _fold(left, live) + _fold(right, live)
        if op == "-":
            return _fold(left, live) - _fold(right, live)
        if type(left) is int:
            return left * _fold(right, live) if left else 0
        if type(right) is int:
            return right * _fold(left, live) if right else 0
        if live & (live - 1) == 0:
            return _fold(left, live) * _fold(right, live)
    combine = mul if op == "*" else add if op == "+" else sub
    values = map(combine, _fold(left, live, True), _fold(right, live, True))
    return list(values) if vector else sum(values)


def solve(n, expr):
    if not n:
        return 0
    return _fold(expr, (1 << n) - 1)
