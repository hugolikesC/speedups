"""Validate the grammar, compare exact totals and sample contract boundaries."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


TESTS = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
         "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def shape(node, conditions):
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
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        assert left != right
        conditions.append(node)
    else:
        op, left, right = node
        assert op in OPS
    nl, hl, dl = shape(left, conditions)
    nr, hr, dr = shape(right, conditions)
    degree = dl + dr if node[0] == "*" else max(dl, dr)
    return nl + nr + 1, max(hl, hr) + 1, degree


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        answer = TESTS[op](a * x**2 + b * x + c, 0)
        return literal(yes if answer else no, x)
    op, left, right = node
    return OPS[op](literal(left, x), literal(right, x))


def checked(seed, n):
    sample = generate(seed, n)
    assert type(sample) is tuple and sample == generate(seed, n)
    length, expr = sample
    assert type(length) is int and length == n
    rules = []
    nodes, depth, degree = shape(expr, rules)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    assert 2 <= len(rules) == len(set(rules)) <= 6
    assert any(rule[2] != 0 for rule in rules)
    return expr


def parameters(expr):
    _, parts, (_, service, credit) = expr
    tariff, limit = parts[5:]
    _, base, (_, rate, square) = tariff
    age = square[1][2]
    local, mobile = service[5:]
    assert 0 < local < mobile and credit[5] == -mobile
    assert 0 <= age <= 9 and 1 <= rate <= 3
    assert 0 < base < limit <= 1200
    # The cap is reached within the first 36 shifts for all contracts.
    first = next(i for i in range(36) if base + rate * (age + i)**2 >= limit)
    return age, base, rate, limit, local, mobile, first


def compare(seed, n, large=False):
    expr = checked(seed, n)
    age, base, rate, limit, local, mobile, first = parameters(expr)
    if large:
        mid = n // 2
        points = {0, 1, first - 1, first, first + 1, mid - 1, mid,
                  mid + 1, mid + 2, n - 2, n - 1}
    else:
        points = range(n)
    subtotal = 0
    for x in points:
        assert 0 <= x < n
        # At the transfer itself labour costs nothing. This version needs
        # neither a separate negative line item nor a square root.
        if 2 * x < n:
            labour = local
        elif 2 * (x - 1) < n:
            labour = 0
        else:
            labour = mobile
        expected = labour + min(limit, base + rate * (age + x)**2)
        value = literal(expr, x)
        assert value == expected, (seed, n, x, value, expected)
        subtotal += value
    if not large:
        answer = direct(n, expr)
        assert type(answer) is int and answer == subtotal, (seed, n, answer, subtotal)


def check():
    variants = set()
    count = 0
    for seed in range(10):
        contract = checked(seed, 1)
        variants.add(contract)
        first = parameters(contract)[-1]
        sizes = set(range(21)) | {24, 31, 36, 50, 72, 95, 128}
        for boundary in (first, 2 * first):
            sizes.update((boundary - 1, boundary, boundary + 1))
        for n in sorted(sizes):
            compare(seed, n)
            count += 1
        for n in (10**15 - 1, 10**15):
            compare(seed, n, large=True)
    assert count >= 200 and len(variants) > 1
    print("All checks passed")


if __name__ == "__main__":
    check()
