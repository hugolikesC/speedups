"""Independent tree interpreter and arithmetic checks at dispatch boundaries."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def inspect(node, seen, depth=1):
    assert depth <= 24
    if type(node) is int:
        assert abs(node) <= 1000000
        return 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        _, relation, a, b, c, left, right = node
        assert type(relation) is str and relation in ("<", "<=", "==", "!=", ">", ">=")
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        assert left != right
        seen.add(node)
    else:
        op, left, right = node
        assert op in ("+", "-", "*")
    nl, dl = inspect(left, seen, depth + 1)
    nr, dr = inspect(right, seen, depth + 1)
    return 1 + nl + nr, dl + dr if node[0] == "*" else max(dl, dr)


def checked(seed, n):
    data = generate(seed, n)
    assert type(data) is tuple and data == generate(seed, n)
    count, expr = data
    assert type(count) is int and count == n and 0 <= n <= 10**15
    rules = set()
    size, degree = inspect(expr, rules)
    assert size <= 95 and degree <= 8
    assert len(rules) == 3 and sum(rule[2] != 0 for rule in rules) == 2
    return expr


def value(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        v = (a * x + b) * x + c
        matches = {"<": v < 0, "<=": v <= 0, "==": v == 0,
                   "!=": v != 0, ">=": v >= 0, ">": v > 0}
        return value(yes if matches[op] else no, x)
    op, left, right = node
    a, b = value(left, x), value(right, x)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def small():
    count = 0
    for seed in range(16):
        for n in range(33):
            expr = checked(seed, n)
            actual = direct(n, expr)
            assert type(actual) is int and actual == sum(value(expr, i) for i in range(n))
            assert generate(seed, n) == (n, expr)
            count += 1
    return count


def large(seed, n):
    expr = checked(seed, n)
    _, booked, (_, waiting, rate) = expr
    # Recover the load from the unsaturated cost expression. The direct
    # loop instead uses the constant in the booking comparison.
    orders = value(waiting[5][1], 0)
    assert orders == booked[4]
    _, fixed, (_, slot, spaces) = booked[5]
    initial = value(spaces, 0)
    growth = value(spaces, 1) - initial
    assert 8 <= initial <= 24 and growth in (2, 4, 6)
    deadline = -rate[4]
    early, late = rate[6], rate[5]
    assert 0 < early < late

    def capacity(waves):
        # Pair the smallest and largest scheduled loads.
        return waves * (2 * initial + (waves - 1) * growth) // 2

    # Find the last active wave by monotone search on cumulative capacity.
    lo, hi = 0, n
    while lo + 1 < hi:
        middle = (lo + hi) // 2
        if capacity(middle) < orders:
            lo = middle
        else:
            hi = middle
    last = lo
    assert 0 < deadline < last < n - 2
    assert capacity(last) < orders <= capacity(last + 1)
    samples = (0, 1, deadline - 1, deadline, deadline + 1,
               last - 1, last, last + 1, last + 2, n - 1)
    for x in samples:
        charge = fixed + slot * (initial + growth * x) if x <= last else 0
        queued = max(0, orders - capacity(x + 1))
        cents = early if x < deadline else late
        assert value(booked, x) == charge
        assert value(waiting, x) == queued
        assert value(rate, x) == cents
        assert value(expr, x) == charge + queued * cents
    assert direct(5, expr) == sum(value(expr, x) for x in range(5))
    return orders == capacity(last + 1)


def main():
    count = small()
    for n in (10**6 + 1, 10**12, 10**15 - 1, 10**15):
        endings = {large(seed, n) for seed in range(16)}
        assert endings == {False, True}
    print(count, "small totals and 64 large sampled schedules passed")


if __name__ == "__main__":
    main()
