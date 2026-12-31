"""Check the generated trees against a literal interpreter and aisle geometry."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


BINARY = {"+": operator.add, "-": operator.sub, "*": operator.mul}
COMPARE = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
           "!=": operator.ne, ">=": operator.ge, ">": operator.gt}


def validate(tree, conditions):
    if type(tree) is int:
        assert abs(tree) <= 10**6
        return 1, 1, 0
    if type(tree) is str:
        assert tree == "x"
        return 1, 1, 1
    assert type(tree) is tuple and type(tree[0]) is str
    if tree[0] == "if":
        _, op, a, b, c, left, right = tree
        assert type(op) is str and op in COMPARE
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        assert left != right
        conditions.append(tree)
    else:
        op, left, right = tree
        assert op in BINARY
    nl, hl, dl = validate(left, conditions)
    nr, hr, dr = validate(right, conditions)
    degree = dl + dr if tree[0] == "*" else max(dl, dr)
    return 1 + nl + nr, 1 + max(hl, hr), degree


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        test = COMPARE[op](a * x * x + b * x + c, 0)
        return literal(yes if test else no, x)
    op, left, right = tree
    return BINARY[op](literal(left, x), literal(right, x))


def checked(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and result == generate(seed, n)
    count, tree = result
    assert type(count) is int and count == n
    conditions = []
    size, depth, degree = validate(tree, conditions)
    assert size <= 95 and depth <= 24 and degree <= 8
    assert 2 <= len(set(conditions)) == len(conditions) <= 6
    assert any(c[2] != 0 for c in conditions)
    return tree


def samples(n, radius):
    points = {0, 1, n - 1, n // 2, n // 5 - 1, n // 5, n // 5 + 1}
    for center, height in ((n // 3, 3 * radius // 5), (2 * n // 3, radius // 2)):
        # Locate the last covered distance using the physical coordinates.
        lo, hi = 0, radius + 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if mid**2 + height**2 <= radius**2:
                lo = mid
            else:
                hi = mid
        points.add(center)
        for edge in (center - lo, center + lo):
            points.update((edge - 1, edge, edge + 1))
    return sorted(points)


def check_points(tree, n, large):
    _, demand, first = tree
    busy, usual = demand[5:]
    video, second = first[5:]
    radio, visit = second[5:]
    onsite, travel = visit[1], visit[2][1]
    assert busy > usual > 0 and 0 < video < radio < onsite and travel > 0
    radius = max(1, n // 4)
    points = samples(n, radius) if large else range(n)
    zones = set()
    total = 0
    for x in points:
        assert 0 <= x < n
        link = (x - n // 3)**2 + (3 * radius // 5)**2 <= radius**2
        voice = (x - 2 * n // 3)**2 + (radius // 2)**2 <= radius**2
        zones.add((link, voice))
        seconds = video if link else radio if voice else onsite + travel * x
        expected = seconds * (busy if 5 * x < n else usual)
        actual = literal(tree, x)
        assert actual == expected, (n, x, actual, expected)
        total += actual
    if large:
        assert len(zones) == 4
    else:
        result = direct(n, tree)
        assert type(result) is int and result == total, (n, result, total)


def check():
    sizes = (*range(41), 59, 60, 61, 79, 80, 81, 123, 255)
    seeds = range(7)
    variants = set()
    for seed in seeds:
        for n in sizes:
            check_points(checked(seed, n), n, False)
        n = 10**15
        tree = checked(seed, n)
        variants.add(tree)
        check_points(tree, n, True)
    assert len(variants) > 1
    print("All checks passed")


if __name__ == "__main__":
    check()
