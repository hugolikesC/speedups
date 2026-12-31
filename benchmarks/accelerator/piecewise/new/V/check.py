"""Validate the integer tree, the literal loop and the quoted floor costs."""

from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def shape(expr, rules):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 0, 1, 1
    if type(expr) is str:
        assert expr == "x"
        return 1, 1, 1
    assert type(expr) is tuple and type(expr[0]) is str
    if expr[0] == "if":
        _, op, a, b, c, left, right = expr
        assert op in (">", ">=") and left != right
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        rules.add((op, a, b, c))
    else:
        op, left, right = expr
        assert op in ("+", "-", "*")
    d1, h1, n1 = shape(left, rules)
    d2, h2, n2 = shape(right, rules)
    degree = d1 + d2 if expr[0] == "*" else max(d1, d2)
    return degree, max(h1, h2) + 1, n1 + n2 + 1


def point(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        value = (a * x + b) * x + c
        hit = value > 0 if op == ">" else value >= 0
        return point(yes if hit else no, x)
    left, right = point(node[1], x), point(node[2], x)
    if node[0] == "+":
        return left + right
    if node[0] == "-":
        return left - right
    return left * right


def checked(seed, n):
    args = generate(seed, n)
    assert type(args) is tuple and args == generate(seed, n)
    size, expr = args
    assert type(size) is int and size == n and 0 <= n <= 10**15
    rules = set()
    degree, depth, count = shape(expr, rules)
    assert degree == 2 and depth <= 24 and count <= 95
    assert len(rules) == 2 and any(a != 0 for _, a, _, _ in rules)
    return expr


def check_large(seed):
    n = 10**15
    expr = checked(seed, n)
    # Recover the raw quote from the seed, independently of the tree.
    rng = Random(seed)
    w, d = rng.randint(4, 9), rng.randint(3, 8)
    price, rebate = rng.randint(220, 350), rng.randint(10, 35)
    capacity, rate = 4 * rng.randint(14, 26), rng.randint(45, 75)
    premium, dispatch = rng.randint(5, 20), rng.randint(1000, 3000)
    largest = (n + w - 1) * (n + d - 1)
    low, high = 0, n - 1
    while low < high:
        mid = (low + high) // 2
        if 2 * (w + mid) * (d + mid) < largest:
            low = mid + 1
        else:
            high = mid
    crew = (capacity - 2 * (w + d)) // 4 + 1
    assert 0 < crew < low < n - 1
    for x in (0, 1, crew - 1, crew, crew + 1, n // 2, low - 1, low, low + 1, n - 1):
        area = (w + x) * (d + x)
        length = 2 * (w + x) + 2 * (d + x)
        expected = price * area + length * rate
        if x >= low:
            expected -= area * rebate
        if x >= crew:
            expected += dispatch + length * premium
        assert point(expr, x) == expected, (seed, x)


def check():
    for seed in range(10):
        for n in range(29):
            expr = checked(seed, n)
            result = direct(n, expr)
            assert type(result) is int
            assert result == sum(point(expr, x) for x in range(n)), (seed, n)
    for seed in (-5, 0, 7, 41, 2**70 + 1):
        check_large(seed)
    print("Passed 290 small totals and 50 large-input point checks")


if __name__ == "__main__":
    check()
