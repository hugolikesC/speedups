"""Check the expression against literal arithmetic and a pallet flow model."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}
TESTS = {">": operator.gt, ">=": operator.ge, "<": operator.lt,
         "<=": operator.le, "==": operator.eq, "!=": operator.ne}


def inspect_node(node, conditions):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        _, op, a, b, c, left, right = node
        assert type(op) is str and op in TESTS
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        assert left != right
        conditions.append(node)
    else:
        op, left, right = node
        assert op in ARITH
    nl, hl, dl = inspect_node(left, conditions)
    nr, hr, dr = inspect_node(right, conditions)
    degree = dl + dr if node[0] == "*" else max(dl, dr)
    return nl + nr + 1, 1 + max(hl, hr), degree


def literal(node, day):
    if type(node) is int:
        return node
    if node == "x":
        return day
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        match = TESTS[op](a * day**2 + b * day + c, 0)
        return literal(yes if match else no, day)
    op, left, right = node
    return ARITH[op](literal(left, day), literal(right, day))


def checked(seed, n):
    case = generate(seed, n)
    assert type(case) is tuple and case == generate(seed, n)
    days, expr = case
    assert type(days) is int and days == n
    rules = []
    nodes, depth, degree = inspect_node(expr, rules)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    assert 2 <= len(rules) == len(set(rules)) <= 6
    assert any(node[2] for node in rules)
    return expr


def compare(seed, n, seen, large=False):
    expr = checked(seed, n)
    _, daily, inspection = expr[6][5]
    high, normal = daily[5:]
    deadline, fee = -inspection[4], inspection[5]
    revision = n // 3
    assert 1 <= deadline - revision <= 4
    assert high > normal > 0 and fee > 0
    first_net = n - revision - 1
    if large:
        points = {0, revision - 1, revision, deadline - 1, deadline, deadline + 1,
                  revision + (n - revision) // 2, n - 3, n - 2, n - 1}
    else:
        points = range(n)

    total = backlog = 0
    for day in points:
        if large:
            # Pair the first and last net arrivals in the elapsed progression.
            elapsed = max(0, day + 1 - revision)
            last_net = first_net - 2 * (elapsed - 1)
            backlog = elapsed * (first_net + last_net) // 2
        elif day >= revision:
            backlog += first_net - 2 * (day - revision)
        assert backlog >= 0
        if day == n - 1:
            assert backlog == 0
        expected = 0
        if day >= deadline:
            if backlog in (24, 72):
                seen.add(backlog)
            if backlog > 24:
                expected = normal if backlog <= 72 else high
                if day == deadline:
                    expected += fee
        cost = literal(expr, day)
        assert cost == expected, (seed, n, day, cost, expected)
        total += cost
    if not large:
        actual = direct(n, expr)
        assert type(actual) is int and actual == total, (seed, n, actual, total)


def check():
    seen = set()
    variants = set()
    for seed in range(8):
        for n in range(54):
            compare(seed, n, seen)
        for n in (10**15 - 1, 10**15):
            compare(seed, n, seen, large=True)
        variants.add(checked(seed, 41))
    assert seen == {24, 72} and len(variants) > 1
    print("All checks passed")


if __name__ == "__main__":
    check()
