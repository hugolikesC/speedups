"""Compare short invoices literally and long invoices by monotone searches."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("panel_workload", path)
    if spec is None or spec.loader is None:
        raise ValueError("expected a workload file")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def polynomial(rule, x):
    return rule[2] * x * x + rule[3] * x + rule[4]


def selected(rule, x):
    value = polynomial(rule, x)
    if rule[1] == "<=":
        return value <= 0
    assert rule[1] == ">="
    return value >= 0


def quote(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        return quote(node[5] if selected(node, x) else node[6], x)
    a, b = quote(node[1], x), quote(node[2], x)
    if node[0] == "+":
        return a + b
    assert node[0] == "*"
    return a * b


def interval_invoice(n, expr):
    _, crane, traffic = expr[2]
    # Locate the minimum by comparing adjacent values of the convex rule.
    left, right = 0, n - 1
    while left < right:
        mid = (left + right) // 2
        if polynomial(crane, mid) <= polynomial(crane, mid + 1):
            right = mid
        else:
            left = mid + 1
    pivot = left
    cuts = {0, n}
    for rule, lo, hi in ((crane, 0, pivot), (crane, pivot, n - 1), (traffic, 0, n - 1)):
        initial = selected(rule, lo)
        if selected(rule, hi) == initial:
            continue
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if selected(rule, mid) == initial:
                lo = mid
            else:
                hi = mid
        assert selected(rule, hi - 1) != selected(rule, hi)
        cuts.add(hi)

    # Between adjacent cuts, symmetric quotes always add to the same amount.
    endpoints = sorted(cuts)
    twice = 0
    for lo, hi in zip(endpoints, endpoints[1:]):
        pair = quote(expr, lo) + quote(expr, hi - 1)
        mid = (lo + hi - 1) // 2
        assert pair == quote(expr, mid) + quote(expr, lo + hi - 1 - mid)
        twice += pair * (hi - lo)
    assert (twice // 2) * 2 == twice
    return twice // 2


def check(workload):
    hits = set()
    count = 0
    for seed in range(64):
        for n in (0, 1, 2, 3, 7, 13, 19, 31, 44, 67, 103):
            size, expr = workload.generate(seed, n)
            actual = solve(size, expr)
            expected = workload.direct(size, expr)
            assert type(actual) is int and actual == expected, (seed, n, actual, expected)
            count += 1
            if not n:
                continue
            assert interval_invoice(n, expr) == expected
            _, crane, traffic = expr[2]
            first, last = selected(crane, 0), selected(crane, n - 1)
            if first and last:
                hits.add("full")
            elif first:
                hits.add("first only")
            elif last:
                hits.add("last only")
            if not selected(traffic, n - 1):
                hits.add("no marshal")
            for x in range(n):
                if polynomial(crane, x) == 0:
                    hits.add("exact reach")
                if selected(crane, x) and selected(traffic, x):
                    hits.add("overlap")
    assert count >= 230
    assert hits == {"full", "first only", "last only", "no marshal", "exact reach", "overlap"}

    for seed in (-27, 0, 19, 128, 2**80 + 5):
        for n in (10**8 + 3, 10**12 + 79, 10**15 - 9, 10**15 - 1, 10**15):
            size, expr = workload.generate(seed, n)
            actual = solve(size, expr)
            expected = interval_invoice(size, expr)
            assert type(actual) is int and actual == expected, (seed, n, actual, expected)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("pass the assigned workload file")
    check(load_workload(sys.argv[1]))
