"""Compare weighted pixel counts with a direct two-dimensional distance test."""

import operator
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _layout, direct, generate


COMPARE = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
           "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
CALCULATE = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def validate(node, conditions):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and node and type(node[0]) is str
    op = node[0]
    if op == "if":
        assert len(node) == 7 and type(node[1]) is str and node[1] in COMPARE
        assert all(type(v) is int and abs(v) <= 10**30 for v in node[2:5])
        assert node[5] != node[6]
        conditions.append(node[1:5])
    else:
        assert op in CALCULATE and len(node) == 3
    ls, lh, ld = validate(node[-2], conditions)
    rs, rh, rd = validate(node[-1], conditions)
    return 1 + ls + rs, 1 + max(lh, rh), ld + rd if op == "*" else max(ld, rd)


def checked(seed, n):
    pair = generate(seed, n)
    assert type(pair) is tuple and len(pair) == 2 and pair == generate(seed, n)
    assert type(pair[0]) is int and pair[0] == n
    conditions = []
    size, depth, degree = validate(pair[1], conditions)
    assert size <= 95 and depth <= 24 and degree <= 8
    assert 2 <= len(conditions) == len(set(conditions)) <= 6
    assert any(a for _, a, _, _ in conditions)
    return pair[1]


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, relation, a, b, c, yes, no = node
        selected = yes if COMPARE[relation](a * x**2 + b * x + c, 0) else no
        return literal(selected, x)
    op, left, right = node
    return CALCULATE[op](literal(left, x), literal(right, x))


def samples(layout, x):
    (cx, cy, r), (gx, gy, inner, outer), medium, high = layout
    if (x - cx)**2 + cy**2 > r**2:
        return 0
    squared = (x - gx)**2 + gy**2
    # Start with the peripheral sample, then add each applicable increment.
    result = 1
    if squared <= outer**2:
        result += medium - 1
    if squared <= inner**2:
        result += high - medium
    return result


def small():
    for i in range(384):
        seed, n = 31 * i - 124, i % 128
        expr = checked(seed, n)
        layout = _layout(seed, n)
        costs = [literal(expr, x) for x in range(n)]
        assert costs == [samples(layout, x) for x in range(n)], (seed, n)
        result = direct(n, expr)
        assert type(result) is int and result == sum(costs), (seed, n)


def edges(cx, cy, radius):
    # Locate both extreme pixel centers without projecting by square root.
    inside, outside = 0, radius + 1
    while inside + 1 < outside:
        offset = (inside + outside) // 2
        if offset**2 + cy**2 <= radius**2:
            inside = offset
        else:
            outside = offset
    assert inside**2 + cy**2 <= radius**2 < outside**2 + cy**2
    return cx - inside, cx + inside


def large():
    clipped = contained = left = right = False
    for n in (10**15 - 1, 10**15):
        for seed in range(-12, 12):
            expr = checked(seed, n)
            layout = _layout(seed, n)
            lens, (gx, gy, inner, outer), medium, high = layout
            a, b = edges(*lens)
            c, d = edges(gx, gy, inner)
            e, f = edges(gx, gy, outer)
            assert 0 < a < c <= gx <= d < b < n - 1
            clipped |= e < a or f > b
            contained |= a <= e and f <= b
            left |= gx < lens[0]
            right |= gx > lens[0]
            points = {0, 1, gx, lens[0], n - 2, n - 1}
            for edge in (a, b, c, d, e, f):
                points.update(x for x in range(edge - 1, edge + 2) if 0 <= x < n)
            weights = set()
            for x in points:
                value = literal(expr, x)
                assert value == samples(layout, x), (seed, n, x)
                weights.add(value)
            assert weights == {0, 1, medium, high}
    assert clipped and contained and left and right


if __name__ == "__main__":
    small()
    large()
    print("Verified 384 complete rows and boundary samples on 48 large rows.")
