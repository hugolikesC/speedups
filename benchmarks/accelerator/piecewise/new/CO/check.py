"""Validate the expression and compare slot prices with a separate ledger."""

from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


ARITHMETIC = {"+": add, "-": sub, "*": mul}
COMPARE = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        matches = COMPARE[op](a * x * x + b * x + c, 0)
        return literal(yes if matches else no, x)
    op, left, right = node
    return ARITHMETIC[op](literal(left, x), literal(right, x))


def inspect(node, guards):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        _, op, a, b, c, left, right = node
        assert type(op) is str and op in COMPARE
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        assert left != right
        guards.add(node)
    else:
        op, left, right = node
        assert op in ARITHMETIC
    nl, hl, dl = inspect(left, guards)
    nr, hr, dr = inspect(right, guards)
    degree = dl + dr if node[0] == "*" else max(dl, dr)
    return nl + nr + 1, max(hl, hr) + 1, degree


def checked(seed, n):
    pair = generate(seed, n)
    assert type(pair) is tuple and pair == generate(seed, n)
    size, expr = pair
    assert type(size) is int and size == n
    guards = set()
    count, height, degree = inspect(expr, guards)
    assert count <= 95 and height <= 24 and degree <= 8
    assert len(guards) == 4 and sum(g[2] != 0 for g in guards) == 2

    delay, outage, online = -expr[4], expr[5], expr[6]
    assert 0 <= delay <= 20
    # Recover the credit schedule from the full-charge leaf, independently
    # of the quadratic coefficients used by the direct implementation.
    full = outage[6][6]
    first, step, cap = -full[1], full[2][1], -outage[4]
    assert 0 < first < cap and step > 0
    rate, files = online[1], online[2]
    quota = -rate[4] - delay
    regular, reduced, storage = rate[5], rate[6], files[1]
    assert regular > reduced > 0 and storage > 0
    assert any(10 * (quota - 1) < q * n <= 10 * quota for q in range(2, 7))

    def ledger(end):
        missed = min(end, delay)
        credit = min(cap, first * missed + step * missed * (missed - 1) // 2)
        live = end - missed
        normal = min(live, quota)
        base = normal * regular + (live - normal) * reduced
        return base + storage * live * (live - 1) // 2 - credit

    return expr, delay, quota, ledger


def check():
    distinct = set()
    coverage = set()
    for seed in (-31, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10):
        for n in (*range(22), 27, 39, 61):
            expr, delay, quota, ledger = checked(seed, n)
            actual = direct(n, expr)
            assert type(actual) is int
            assert actual == sum(literal(expr, x) for x in range(n)) == ledger(n), (seed, n)
            for x in range(min(delay, n)):
                amount = literal(expr, x)
                full = literal(expr[5][6][6], x)
                if amount == full:
                    coverage.add("full")
                elif amount == 0:
                    coverage.add("exhausted")
                else:
                    assert full < amount < 0
                    coverage.add("partial")
        n = 10**15
        expr, delay, quota, ledger = checked(seed, n)
        distinct.add(expr)
        change = delay + quota
        assert delay < change < n
        samples = set(range(delay + 2))
        samples.update((change - 1, change, change + 1, n // 2, n - 1))
        for x in samples:
            assert literal(expr, x) == ledger(x + 1) - ledger(x), (seed, x)
    assert len(distinct) > 1
    assert coverage == {"full", "exhausted", "partial"}


if __name__ == "__main__":
    check()
