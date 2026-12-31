"""Check generated trees, totals and individual days near price changes."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _days, direct, generate


BINARY = {"+": operator.add, "-": operator.sub, "*": operator.mul}
TEST = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
        "!=": operator.ne, ">=": operator.ge, ">": operator.gt}


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        chosen = yes if TEST[op](a*x*x + b*x + c, 0) else no
        return literal(chosen, x)
    op, left, right = node
    return BINARY[op](literal(left, x), literal(right, x))


def inspect(node, conditions):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 0, 1, 1
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    op = node[0]
    if op == "if":
        _, rel, a, b, c, left, right = node
        assert type(rel) is str and rel in TEST
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        assert left != right
        conditions.append(node)
    else:
        assert op in BINARY
        _, left, right = node
    dl, hl, nl = inspect(left, conditions)
    dr, hr, nr = inspect(right, conditions)
    degree = dl + dr if op == "*" else max(dl, dr)
    return degree, 1 + max(hl, hr), 1 + nl + nr


def checked(seed, n):
    job = generate(seed, n)
    assert type(job) is tuple and job == generate(seed, n)
    size, expr = job
    assert type(size) is int and size == n and 0 <= n <= 10**15
    conditions = []
    degree, depth, nodes = inspect(expr, conditions)
    assert degree <= 8 and depth <= 24 and nodes <= 95
    assert 2 <= len(conditions) == len(set(conditions)) <= 6
    assert any(node[2] != 0 for node in conditions)
    boards, paper, thread, plate = conditions
    opening = expr[1][1][2]
    assert boards[1:5] == (">=", 1, 2*opening-1, -n*(2*opening+n-1)//2)
    first, delivery = -plate[4], -thread[4]
    last = -paper[3] - first
    assert paper[1:3] == ("<=", 1) and paper[4] == first*last
    assert plate[1:4] == ("==", 0, 1) and plate[6] == 0
    assert thread[1:4] == ("<", 0, 1)
    assert 0 <= first <= delivery <= last <= max(0, n-1)
    return expr, conditions


def check_large(seed, n):
    expr, (boards, paper, thread, plate) = checked(seed, n)
    lo, hi = 0, n
    while lo < hi:
        mid = (lo + hi) // 2
        if literal(boards, mid) == boards[5]:
            hi = mid
        else:
            lo = mid + 1
    assert 0 < lo < n
    first = -plate[4]
    last = -paper[3] - first
    boundaries = (0, first, -thread[4], lo, last+1, n)
    samples = {x+d for x in boundaries for d in (-2, -1, 0, 1, 2)}
    samples.update(n*i//17 for i in range(17))
    for day in samples:
        if 0 <= day < n:
            value = _days(day, day+1, expr)
            assert type(value) is int and value == literal(expr, day)
    for node in (boards, paper, thread, plate):
        assert {literal(node, x) for x in samples if 0 <= x < n} == set(node[5:])


def main():
    for seed in range(320):
        n = seed % 80
        expr, _ = checked(seed, n)
        total = direct(n, expr)
        assert type(total) is int
        assert total == sum(literal(expr, day) for day in range(n)), (seed, n)
    for seed in (-19, 0, 7, 53, 10**20):
        check_large(seed, 10**15)
        check_large(seed, 10**15 - 1)


if __name__ == "__main__":
    main()
