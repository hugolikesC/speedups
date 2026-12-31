"""Check exact totals and sample large shipments without traversing them."""

import operator
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from workload import direct, generate


REL = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
BIN = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def shape(node, tests):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 0, 1, 1
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        _, rel, a, b, c, left, right = node
        assert type(rel) is str and rel in REL and left != right
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        tests.append(node)
    else:
        op, left, right = node
        assert op in BIN
    d, h, count = shape(left, tests)
    e, k, size = shape(right, tests)
    degree = d + e if node[0] == "*" else max(d, e)
    return degree, max(h, k) + 1, count + size + 1


def checked(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    size, expr = result
    assert type(size) is int and size == n and 0 <= n <= 10**15
    tests = []
    degree, depth, count = shape(expr, tests)
    assert degree <= 8 and depth <= 24 and count <= 95
    assert 2 <= len(tests) <= 6 and len(tests) == len(set(tests))
    assert any(node[2] for node in tests)
    return expr


def value(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        branch = yes if REL[op](a*x*x + b*x + c, 0) else no
        return value(branch, x)
    op, left, right = node
    return BIN[op](value(left, x), value(right, x))


def shifted(node, start):
    # Substitute x + start. Only conditions in this application use x.
    if type(node) is int:
        return node
    if node[0] == "if":
        tag, op, a, b, c, yes, no = node
        return (tag, op, a, 2*a*start + b, (a*start + b)*start + c,
                shifted(yes, start), shifted(no, start))
    op, left, right = node
    return op, shifted(left, start), shifted(right, start)


def transition(rule, lo, hi):
    # Find the first departure from the initial value on a monotone segment.
    initial = value(rule, lo)
    assert value(rule, hi) != initial
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if value(rule, mid) == initial:
            lo = mid
        else:
            hi = mid
    return hi


def check_large(seed):
    n = 10**15
    expr = checked(seed, n)
    _, (_, trays, correction), withdrawn = expr
    first = transition(trays, 0, n // 2)
    last = transition(trays, n // 2, n - 1) - 1
    change = transition(correction, 0, n - 1)
    assert 0 < first < change < last < n - 1
    for boundary in (0, first, change, last, n - 1):
        for x in range(max(0, boundary - 2), min(n, boundary + 3)):
            assert (value(withdrawn, x) > 0) == (x in (first, last))
            assert direct(1, shifted(expr, x)) == value(expr, x)


def main():
    variations = set()
    for seed in range(20):
        for n in range(17):
            expr = checked(seed, n)
            total = direct(n, expr)
            assert type(total) is int
            assert total == sum(value(expr, x) for x in range(n))
            if n == 1:
                assert value(expr[2], 0) > 0
            if n == 16:
                variations.add(expr)
    assert len(variations) > 1
    for seed in range(8):
        check_large(seed)
    print("340 small shipments and boundary samples from 8 large shipments passed.")


if __name__ == "__main__":
    main()
