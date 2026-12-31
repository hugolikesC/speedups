"""Verify literal costs, dimensions and totals for the frame schedule."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


BINARY = {"+": operator.add, "-": operator.sub, "*": operator.mul}
RELATION = {"<": operator.lt, "<=": operator.le, ">": operator.gt,
            ">=": operator.ge, "==": operator.eq, "!=": operator.ne}


def inspect_tree(node, rules):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        _, relation, a, b, c, lhs, rhs = node
        assert type(relation) is str and relation in RELATION
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        assert lhs != rhs
        rules.append(node)
    else:
        op, lhs, rhs = node
        assert op in BINARY
    ls, lh, ld = inspect_tree(lhs, rules)
    rs, rh, rd = inspect_tree(rhs, rules)
    degree = ld + rd if node[0] == "*" else max(ld, rd)
    return 1 + ls + rs, 1 + max(lh, rh), degree


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        return literal(yes if RELATION[op](a * x**2 + b * x + c, 0) else no, x)
    op, lhs, rhs = node
    return BINARY[op](literal(lhs, x), literal(rhs, x))


def schema(seed, n):
    case = generate(seed, n)
    assert type(case) is tuple and case == generate(seed, n)
    count, expr = case
    assert type(count) is int and count == n
    rules = []
    size, depth, degree = inspect_tree(expr, rules)
    assert size <= 95 and depth <= 24 and degree <= 8
    assert 2 <= len(rules) == len(set(rules)) <= 6
    assert any(rule[2] != 0 for rule in rules)
    return expr


def check_small(seed, n):
    expr = schema(seed, n)
    expected = sum(literal(expr, x) for x in range(n))
    actual = direct(n, expr)
    assert type(actual) is int and actual == expected, (seed, n, actual, expected)


def check_large(seed, n):
    expr = schema(seed, n)
    _, (_, assembly, fit), (_, extra, stop) = expr
    _, corners, (_, rate, (_, start, _)) = assembly
    heavy, light = fit[5:]
    wide, tall = extra[5], extra[6][5]
    saved = -stop[5]
    assert 0 < light < heavy and 0 < saved < corners
    side_sum = 2 * start + n - 1

    # Sample both sides of each aspect ratio threshold and the square.
    points = {0, 1, n - 2, n - 1}
    for width in (side_sum // 3, side_sum // 2, 2 * side_sum // 3):
        points.update(width - start + delta for delta in range(-2, 3))
    found = set()
    for x in points:
        assert 0 <= x < n
        width, height = start + x, start + n - 1 - x
        cost = corners + width * rate + (heavy if width * height >= 6400 else light)
        if max(width, height) > 2 * min(width, height):
            cost += wide if width > height else tall
            found.add("wide" if width > height else "tall")
        elif width == height:
            cost -= saved
            found.add("square")
        else:
            found.add("normal")
        assert literal(expr, x) == cost, (seed, n, x)
    assert {"wide", "tall", "normal"} <= found
    assert ("square" in found) == (n % 2 == 1)


def check():
    variants = set()
    count = 0
    for seed in range(8):
        one = schema(seed, 1)
        variants.add(one)
        _, (_, assembly, _), _ = one
        _, _, (_, _, (_, start, _)) = assembly
        sizes = set(range(26)) | {40, 75, 115, 160, 207}
        # A square of side 80 just meets the fitting threshold. The
        # neighbouring sizes move the peak below or above it.
        for center in (start + 1, 161 - 2 * start, 1 + 6400 // start - start):
            sizes.update((center - 1, center, center + 1))
        for n in sorted(sizes):
            check_small(seed, n)
            count += 1
        check_large(seed, 10**15 - 1)
        check_large(seed, 10**15)
    assert count >= 200 and len(variants) > 1
    print("All checks passed")


if __name__ == "__main__":
    check()
