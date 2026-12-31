"""Check row totals and integer circle boundaries without scanning long rows."""

from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def inspect(node, rules, depth=1):
    assert depth <= 24
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        _, op, a, b, c, left, right = node
        assert op in ("<", "<=", "==", "!=", ">", ">=") and type(op) is str
        assert all(type(z) is int and abs(z) <= 10**30 for z in (a, b, c))
        assert left != right
        rules.add(node)
    else:
        op, left, right = node
        assert op in ("+", "-", "*")
    count_a, degree_a = inspect(left, rules, depth + 1)
    count_b, degree_b = inspect(right, rules, depth + 1)
    degree = degree_a + degree_b if node[0] == "*" else max(degree_a, degree_b)
    return count_a + count_b + 1, degree


def checked(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and result == generate(seed, n)
    size, expr = result
    assert type(size) is int and size == n and 0 <= n <= 10**15
    rules = set()
    count, degree = inspect(expr, rules)
    assert count <= 95 and degree <= 8
    assert len(rules) == 3 and all(rule[2] != 0 for rule in rules)
    return expr


def value(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        q = a * x * x + b * x + c
        match = {"<": q < 0, "<=": q <= 0, "==": q == 0, "!=": q != 0,
                 ">": q > 0, ">=": q >= 0}
        return value(yes if match[op] else no, x)
    op, left, right = node
    u, v = value(left, x), value(right, x)
    if op == "+":
        return u + v
    if op == "-":
        return u - v
    assert op == "*"
    return u * v


def interval(centre, radius, height, strict=False):
    # On an integer grid a strict radius test lowers the square bound by one.
    limit = radius**2 - height**2 - int(strict)
    if limit < 0:
        return range(0)
    half = isqrt(limit)
    return range(centre - half, centre + half + 1)


def translate(node, origin):
    """Move a column to index zero so the literal loop can sample one cell."""
    if type(node) is int:
        return node
    if node[0] == "+":
        return ("+", translate(node[1], origin), translate(node[2], origin))
    _, op, a, b, c, yes, no = node
    return ("if", op, a, b + 2 * a * origin, a * origin**2 + b * origin + c,
            translate(yes, origin), translate(no, origin))


def large(seed, n):
    expr = checked(seed, n)
    _, colour, finish = expr
    fill, rim = colour[5][5:]
    background, foil = colour[6], finish[5]
    assert 0 < background < fill < rim and foil > 0
    centre, radius = 44 * n // 100, 32 * n // 100
    spot = 68 * n // 100
    row = isqrt(colour[4] + radius**2 - centre**2)
    assert row in {p * n // 100 for p in range(28)}
    outer = interval(centre, radius, row)
    inner = interval(centre, 20 * n // 100, row, strict=True)
    highlight = interval(spot, 10 * n // 100, row - 12 * n // 100)
    assert 0 < outer.start < outer.stop < n
    samples = {0, n - 1, n // 2, centre, spot}
    for span in (outer, inner, highlight):
        if span:
            for edge in (span.start, span.stop):
                samples.update((edge - 1, edge, edge + 1))
    for x in samples:
        assert 0 <= x < n
        price = fill if x in inner else rim if x in outer else background
        expected = price + (foil if x in highlight else 0)
        assert value(expr, x) == expected, (seed, n, x)
        assert direct(1, translate(expr, x)) == expected, (seed, n, x)
    return len(highlight), len(inner)


def main():
    count = 0
    for seed in range(12):
        for n in range(32):
            expr = checked(seed, n)
            cost = direct(n, expr)
            assert type(cost) is int and cost == sum(value(expr, x) for x in range(n))
            assert generate(seed, n) == (n, expr)
            count += 1
    assert generate(0, 100) != generate(1, 100)
    spans = [large(seed, 10**15) for seed in range(96)]
    assert any(foil == 1 for foil, _ in spans)
    assert any(foil == 0 for foil, _ in spans)
    assert any(core == 0 for _, core in spans)
    assert any(foil > 1 and core > 1 for foil, core in spans)
    for seed in (-7, 0, 1, 2):
        large(seed, 10**15 - 1)
    print(count, "small rows and 100 large sampled rows passed")


if __name__ == "__main__":
    main()
