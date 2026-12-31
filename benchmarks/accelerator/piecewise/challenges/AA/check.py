"""Certify each long prefix algebraically and inspect at most four final costs."""

from math import comb
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


TEST = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}


def shape(expr, guards):
    if type(expr) is int:
        assert abs(expr) <= 10**6
        return 1, 1, 0
    if type(expr) is str:
        assert expr == "x"
        return 1, 1, 1
    assert type(expr) is tuple and expr and type(expr[0]) is str
    op = expr[0]
    if op == "if":
        assert len(expr) == 7
        _, test, a, b, c, left, right = expr
        assert type(test) is str and test in TEST
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        guards.append((test, a, b, c))
    else:
        assert len(expr) == 3 and op in ("+", "-", "*")
        _, left, right = expr
    n1, h1, k1 = shape(left, guards)
    n2, h2, k2 = shape(right, guards)
    return 1 + n1 + n2, 1 + max(h1, h2), k1 + k2 if op == "*" else max(k1, k2)


def point(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, test, a, b, c, yes, no = expr
        hit = TEST[test](a * x**2 + b * x + c, 0)
        return point(yes if hit else no, x)
    left = point(expr[1], x)
    right = point(expr[2], x)
    if expr[0] == "*":
        return left * right
    return left + right if expr[0] == "+" else left - right


def prefix_polynomial(expr, end):
    """Coefficients in increasing powers of u, where x = end - u."""
    if type(expr) is int:
        return [expr]
    if expr == "x":
        return [end, -1]
    op = expr[0]
    if op == "if":
        _, test, a, b, c, yes, no = expr
        # A nonzero constant and no opposing coefficient guarantee a
        # strict, fixed sign over every nonnegative u in this prefix.
        constant = (a * end + b) * end + c
        linear = -(2 * a * end + b)
        assert constant and constant * linear >= 0 and constant * a >= 0
        chosen = yes if TEST[test](constant, 0) else no
        return prefix_polynomial(chosen, end)
    p = prefix_polynomial(expr[1], end)
    q = prefix_polynomial(expr[2], end)
    if op == "*":
        out = [0] * (len(p) + len(q) - 1)
        for i, a in enumerate(p):
            for j, b in enumerate(q):
                out[i + j] += a * b
        return out
    out = p + [0] * max(0, len(q) - len(p))
    for i, b in enumerate(q):
        out[i] += b if op == "+" else -b
    return out


def total(n, expr):
    width = max(0, n - 4)
    tail = sum(point(expr, x) for x in range(width, n))
    if not width:
        return tail
    poly = prefix_polynomial(expr, width - 1)
    # Telescope (u+1)**(j+1) - u**(j+1) to recover each power sum.
    powers = []
    for j in range(len(poly)):
        lower = sum(comb(j + 1, i) * powers[i] for i in range(j))
        s, remainder = divmod(width**(j + 1) - lower, j + 1)
        assert not remainder
        powers.append(s)
    return sum(c * s for c, s in zip(poly, powers)) + tail


def main():
    records = cases()
    assert type(records) is tuple and len(records) == 8
    labels = set()
    relations = set()
    all_guards = []
    multiple = False
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, n, expr, expected = record
        assert type(label) is str and label.isalpha() and label.isascii() and label.islower()
        assert len(label) <= 12 and label not in labels
        labels.add(label)
        assert type(n) is int and 1 <= n <= 10**15
        assert type(expected) is int
        guards = []
        nodes, depth, degree = shape(expr, guards)
        assert nodes <= 95 and depth <= 24 and degree <= 8
        r = n - 1
        assert any(a and 2 * a * r + b == 0 and a * r * r == c
                   for _, a, b, c in guards)
        relations.update(test for test, _, _, _ in guards)
        all_guards.extend(guards)
        multiple |= len(guards) >= 3
        actual = total(n, expr)
        assert actual == expected, (label, actual, expected)
    assert multiple and relations == set(TEST)
    assert any(abs(a) == 1 and b*b - 4*a*c == 1 for _, a, b, c in all_guards)
    assert any(abs(c) == 10**30 for _, a, b, c in all_guards)
    assert any(n == 1 for _, n, _, _ in records)
    assert sum(n >= 10**15 - 5 for _, n, _, _ in records) >= 5
    print("All eight endpoint cases matched exact prefix and tail totals.")


if __name__ == "__main__":
    main()
