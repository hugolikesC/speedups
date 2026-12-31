"""Certify constant-sign intervals, then sum their finite differences."""

from math import comb
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


RELATIONS = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}


def inspect(node, guards):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 0, 1, 1
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    op = node[0]
    if op == "if":
        _, relation, a, b, c, left, right = node
        assert type(relation) is str and relation in RELATIONS
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        guards.append((relation, a, b, c))
    else:
        assert op in ("+", "-", "*")
        _, left, right = node
    u, h, size = inspect(left, guards)
    v, k, count = inspect(right, guards)
    return (u + v if op == "*" else max(u, v)), max(h, k) + 1, size + count + 1


def value(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, relation, a, b, c, yes, no = node
        hit = RELATIONS[relation]((a*x + b)*x + c, 0)
        return value(yes if hit else no, x)
    op, left, right = node
    u, v = value(left, x), value(right, x)
    if op == "+":
        return u + v
    if op == "-":
        return u - v
    return u * v


def fixed_signs(guards, lo, hi):
    for _, a, b, c in guards:
        points = (lo, hi - 1)
        if a:
            # The integer extrema occur at an endpoint or a neighbor
            # of the real vertex. Floor division works for either sign.
            vertex = (-b) // (2*a)
            points += tuple(t for t in (vertex, vertex + 1) if lo <= t < hi)
        values = tuple(a*t*t + b*t + c for t in points)
        lower, upper = min(values), max(values)
        if lower <= 0 <= upper and lower != upper:
            return False
    return True


def total(expr, degree, guards, lo, hi):
    count = hi - lo
    if count <= 20:
        return sum(value(expr, t) for t in range(lo, hi))
    if not fixed_signs(guards, lo, hi):
        mid = (lo + hi) // 2
        return total(expr, degree, guards, lo, mid) + total(expr, degree, guards, mid, hi)
    # Each selected branch stays fixed. One extra difference must vanish.
    row = tuple(value(expr, lo + j) for j in range(degree + 2))
    answer = 0
    for order in range(degree + 1):
        answer += row[0] * comb(count, order + 1)
        row = tuple(y-x for x, y in zip(row, row[1:]))
    assert row == (0,)
    return answer


def check():
    records = cases()
    assert type(records) is tuple and len(records) == 8 and records == cases()
    labels, seen = set(), set()
    large = tiny = multiple = 0
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, n, expr, expected = record
        assert type(label) is str and label.isascii() and label.islower() and label.isalpha()
        assert label not in labels and len(label) <= 24
        labels.add(label)
        assert type(expected) is int and type(n) is int and 0 <= n <= 10**15
        guards = []
        degree, depth, size = inspect(expr, guards)
        assert degree <= 8 and depth <= 24 and size <= 95
        actual = total(expr, degree, guards, 0, n)
        assert actual == expected, (label, actual, expected)
        large += n >= 10**15 - 1
        tiny += n <= 1
        multiple += len(guards) > 1
        seen.update(g[0] for g in guards)
    assert large >= 3 and tiny and multiple and seen == set(RELATIONS)
    print("Passed eight exact totals, all relation operators and schema checks")


if __name__ == "__main__":
    check()
