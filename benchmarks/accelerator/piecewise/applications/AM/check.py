"""Check the overtime budget against a literal interpreter and sampled loads."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate

REL = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def shape(node, tests):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        _, op, a, b, c, left, right = node
        assert op in REL and left != right
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        tests.append((op, a, b, c))
    else:
        op, left, right = node
        assert op in OPS
    nl, hl, dl = shape(left, tests)
    nr, hr, dr = shape(right, tests)
    return 1 + nl + nr, 1 + max(hl, hr), dl + dr if op == "*" else max(dl, dr)


def literal(expr, day):
    if type(expr) is int:
        return expr
    if expr == "x":
        return day
    if expr[0] == "if":
        _, relation, a, b, c, yes, no = expr
        choose = REL[relation](a*day*day + b*day + c, 0)
        return literal(yes if choose else no, day)
    op, left, right = expr
    return OPS[op](literal(left, day), literal(right, day))


def checked(seed, n):
    pair = generate(seed, n)
    assert type(pair) is tuple and pair == generate(seed, n)
    length, expr = pair
    assert type(length) is int and length == n and 0 <= length <= 10**15
    tests = []
    nodes, depth, degree = shape(expr, tests)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    assert len(tests) == len(set(tests)) == 3
    assert sum(a != 0 for _, a, _, _ in tests) == 2
    return expr


def sample_large(seed):
    n = 10**15
    expr = checked(seed, n)
    _, callout, labor = expr[5]
    _, pallets, (_, minutes, rate) = labor
    headroom, growth = -expr[4], expr[2]
    cap = pallets[6]
    switch = -rate[4]
    assert 0 < headroom and 0 < cap and 16 < switch < n - 1
    assert 0 < rate[5] < rate[6]
    points = (*range(16), switch - 1, switch, switch + 1, n - 1)
    for day in points:
        # Total additions are twice the growth times a triangular number.
        added = 2 * growth * (day * (day + 1) // 2)
        extra = min(cap, max(0, added - headroom))
        price = rate[5] if day < switch else rate[6]
        cost = callout + minutes * extra * price if extra else 0
        assert literal(expr, day) == cost
    assert literal(expr, 0) == 0
    assert literal(expr, switch) > literal(expr, switch - 1) > 0


def main():
    variants = set()
    for seed in range(32):
        for n in (0, 1, 3, 5, 6, 7, 8, 9, 10, 12, 16, 27, 64, 101):
            expr = checked(seed, n)
            expected = sum(literal(expr, day) for day in range(n))
            total = direct(n, expr)
            assert type(total) is int and total == expected, (seed, n)
            if n == 27:
                variants.add(expr)
        sample_large(seed)
    assert len(variants) > 1
    print("Passed 448 short budgets and 32 long-horizon boundary checks.")


if __name__ == "__main__":
    main()
