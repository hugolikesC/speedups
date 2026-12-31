"""Check the hand totals by exact root isolation and polynomial summation."""

from math import comb, isqrt
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def integer_roots(a, b, c):
    # Every nonconstant condition in this set has only integer roots.
    if a == 0:
        assert b and (-c) % b == 0
        return ((-c) // b,)
    disc = b * b - 4 * a * c
    delta = isqrt(disc)
    assert delta * delta == disc
    numerators = (-b - delta, -b + delta)
    assert all(v % (2 * a) == 0 for v in numerators)
    return tuple(v // (2 * a) for v in numerators)


def inspect(node, roots):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 0, 1, 1
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        assert len(node) == 7 and type(node[1]) is str
        assert node[1] in ("<", "<=", "==", "!=", ">=", ">")
        assert all(type(c) is int and abs(c) <= 10**30 for c in node[2:5])
        roots.update(integer_roots(*node[2:5]))
    else:
        assert len(node) == 3 and node[0] in ("+", "-", "*")
    a, left, m = inspect(node[-2], roots)
    b, right, k = inspect(node[-1], roots)
    degree = a + b if node[0] == "*" else max(a, b)
    return degree, 1 + max(left, right), 1 + m + k


def coefficients(node, x):
    if type(node) is int:
        return (node,)
    if node == "x":
        return (0, 1)
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        relation = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
                    "!=": operator.ne, ">=": operator.ge, ">": operator.gt}[op]
        branch = yes if relation((a * x + b) * x + c, 0) else no
        return coefficients(branch, x)
    a, b = coefficients(node[1], x), coefficients(node[2], x)
    if node[0] == "*":
        result = [0] * (len(a) + len(b) - 1)
        for i, u in enumerate(a):
            for j, v in enumerate(b):
                result[i+j] += u * v
    else:
        result = list(a) + [0] * max(0, len(b) - len(a))
        for j, v in enumerate(b):
            result[j] += v if node[0] == "+" else -v
    return tuple(result)


def prefix(poly, stop):
    # Telescope (x+1)^(p+1) - x^(p+1) to recover each power sum.
    moments = []
    for p in range(len(poly)):
        rest = sum(comb(p+1, j) * v for j, v in enumerate(moments))
        total, remainder = divmod(stop**(p+1) - rest, p+1)
        assert remainder == 0
        moments.append(total)
    return sum(c * v for c, v in zip(poly, moments))


def check():
    for power in range(9):
        monomial = (0,) * power + (1,)
        for stop in range(13):
            assert prefix(monomial, stop) == sum(x**power for x in range(stop))
    items = cases()
    assert type(items) is tuple and len(items) == 8
    labels = set()
    for item in items:
        assert type(item) is tuple and len(item) == 4
        label, n, expr, expected = item
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert len(label) <= 40 and label not in labels
        labels.add(label)
        assert type(n) is int and 0 <= n <= 10**15 and type(expected) is int
        roots = set()
        degree, depth, nodes = inspect(expr, roots)
        assert degree <= 8 and depth <= 24 and nodes <= 95
        assert roots.intersection((0, n))
        cuts = sorted({0, n} | {edge for r in roots for edge in (r, r+1) if 0 <= edge <= n})
        total = 0
        for first, stop in zip(cuts, cuts[1:]):
            poly = coefficients(expr, first)
            assert poly == coefficients(expr, stop-1)
            total += prefix(poly, stop) - prefix(poly, first)
        assert total == expected, (label, total, expected)
    assert sum(n >= 10**15 - 100 for _, n, _, _ in items) >= 3
    assert any(n <= 1 for _, n, _, _ in items)
    print("Eight endpoint totals, expression constraints and 117 power sums verified")


if __name__ == "__main__":
    check()
