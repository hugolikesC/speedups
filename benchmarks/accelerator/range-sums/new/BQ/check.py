"""Check the literal expression and reconstruct the printed copies."""

from itertools import combinations
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def value(node, position):
    if type(node) is int:
        return node
    if node[0] == "var":
        return position[node[1]]
    op, a, b = node
    left, right = value(a, position), value(b, position)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op == "*"
    return left * right


def interpret(bounds, expr, prefix=()):
    if len(prefix) == len(bounds):
        return value(expr, prefix)
    row = bounds[len(prefix)]
    stop = row[0]
    for i, number in enumerate(prefix):
        stop += row[i + 1] * number
    return sum(interpret(bounds, expr, prefix + (j,)) for j in range(stop))


def print_order(n, expr):
    # Construct the individual stand orders from left to right.
    pack, fixed, pitch = expr[1][1] // 2, expr[2][1], expr[2][2][1]
    total = 0
    for left, right in combinations(range(n), 2):
        length = fixed
        for _ in range(left, right):
            length += pitch
        for stand in range(left, right + 1):
            quantity = pack if stand in (left, right) else 1
            total += quantity * length
    return total


def inspect_expr(node):
    if type(node) is int:
        assert -1_000_000 <= node <= 1_000_000
        return 1, 1, 0
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < 2
        return 1, 1, 1
    op, left, right = node
    assert op in ("+", "-", "*")
    a, b, c = inspect_expr(left)
    d, e, f = inspect_expr(right)
    return a + d + 1, max(b, e) + 1, c + f if op == "*" else max(c, f)


def validated(seed, n):
    job = generate(seed, n)
    assert type(job) is tuple and job == generate(seed, n)
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (0, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(v) is int for v in row)
    count, depth, degree = inspect_expr(expr)
    assert count <= 63 and depth <= 24 and degree == 2
    assert 16 <= expr[1][1] <= 46 and expr[1][1] == 2 * (expr[1][1] // 2)
    assert 80 <= expr[2][1] <= 111 and 18 <= expr[2][2][1] <= 33
    return bounds, expr


def hand_example():
    bounds = ((4,), (0, 1))
    distance = ("-", ("var", 0), ("var", 1))
    expr = ("*", ("+", 20, ("-", distance, 1)), ("+", 80, ("*", 20, distance)))
    # Three adjacent pairs, two pairs with one display, one with two displays.
    expected = 3 * 20 * 100 + 2 * 21 * 120 + 22 * 140
    assert expected == 14120 == direct(bounds, expr) == interpret(bounds, expr)
    assert print_order(4, expr) == expected


if __name__ == "__main__":
    hand_example()
    templates = set()
    cases = 0
    for seed in (*range(23), -17, 2**101 + 3):
        template = generate(seed, 0)[1]
        templates.add(template)
        for n in range(9):
            bounds, expr = validated(seed, n)
            assert expr == template
            result = direct(bounds, expr)
            assert type(result) is int
            assert result == interpret(bounds, expr) == print_order(n, expr)
            cases += 1
    assert cases >= 150 and len(templates) > 1
    assert validated(11, 10**12)[1] == generate(11, 0)[1]
