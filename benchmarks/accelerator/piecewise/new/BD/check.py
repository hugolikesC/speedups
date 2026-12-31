"""Validate generated trees and independently check the price of a segment."""

from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1000000
        return 1, 1, 0, ()
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1, ()
    assert type(node) is tuple and type(node[0]) is str
    op = node[0]
    if op == "if":
        _, relation, a, b, c, yes, no = node
        assert relation in ("<", "<=", "==", "!=", ">=", ">") and yes != no
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        conditions = (node,)
    else:
        assert op in ("+", "-", "*") and len(node) == 3
        conditions = ()
    s, h, d, tests = shape(node[-2])
    t, k, e, more = shape(node[-1])
    degree = d + e if op == "*" else max(d, e)
    return s + t + 1, 1 + max(h, k), degree, conditions + tests + more


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        p = (a * x + b) * x + c
        take = {"<": p < 0, "<=": p <= 0, "==": p == 0, "!=": p != 0,
                ">=": p >= 0, ">": p > 0}[op]
        return literal(yes if take else no, x)
    left, right = literal(node[1], x), literal(node[2], x)
    if node[0] == "+":
        return left + right
    if node[0] == "-":
        return left - right
    return left * right


def checked(seed, n):
    args = generate(seed, n)
    assert type(args) is tuple and len(args) == 2 and args == generate(seed, n)
    size, expr = args
    assert type(size) is int and size == n
    nodes, depth, degree, tests = shape(expr)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    assert 2 <= len(set(tests)) == len(tests) <= 6
    assert any(test[2] for test in tests)
    return expr


def clips(count):
    return count * (count + 1) // 2


def check_large(seed):
    n = 10**15
    expr = checked(seed, n)
    _, media, index = expr[1]
    _, transfer, holding = expr[2]
    base, adjustment = transfer[1:]
    urgent = -adjustment[4]
    cutoff = n - media[4]
    # Solve the quadratic by completing the square. Sample both sides of
    # both roots, the transfer rate boundary and the isolated end points.
    first = (n - isqrt((n + 1)**2 - 4 * cutoff)) // 2
    last = n - first - 1
    assert 1 < first < last < n - 2 and 1 < urgent < n - 1
    samples = {0, 1, n // 2, n - 2, n - 1}
    for boundary in (urgent, first, last):
        samples.update((boundary - 1, boundary, boundary + 1))
    for x in samples:
        # Subtract clips lying wholly to either side of this segment.
        containing = clips(n) - clips(x) - clips(n - x - 1)
        assert (containing >= cutoff) == (first <= x <= last)
        payload = media[5] if containing >= cutoff else media[6]
        metadata = index[5] if x in (0, n - 1) else index[6]
        rate = base + (adjustment[5] if x < urgent else adjustment[6])
        amount = payload + metadata
        expected = amount * rate + amount * x * holding[1]
        assert literal(expr, x) == expected, (seed, x)
    return len(samples)


def main():
    small = 0
    for seed in range(-5, 5):
        for n in (*range(20), 29, 31, 48, 63, 75, 96):
            expr = checked(seed, n)
            answer = direct(n, expr)
            assert type(answer) is int
            assert answer == sum(literal(expr, x) for x in range(n)), (seed, n)
            small += 1
    points = sum(check_large(seed) for seed in (0, 5, 33, -91, 2**80))
    print(f"Checked {small} small totals and {points} long-input samples")


if __name__ == "__main__":
    main()
