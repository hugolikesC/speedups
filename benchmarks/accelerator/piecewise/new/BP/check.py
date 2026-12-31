"""Verify the layout with a tree interpreter and independent circle cuts."""

from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(node, guards):
    if type(node) is int:
        assert abs(node) <= 1000000
        return 1, 1
    assert type(node) is tuple and len(node) == 7
    op, relation, a, b, c, yes, no = node
    assert type(op) is str and op == "if"
    assert type(relation) is str and relation in ("<", "<=")
    assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
    assert yes != no
    guards.append(node)
    left, dl = validate(yes, guards)
    right, dr = validate(no, guards)
    return 1 + left + right, 1 + max(dl, dr)


def literal(node, x):
    if type(node) is int:
        return node
    _, relation, a, b, c, yes, no = node
    value = a * x * x + b * x + c
    take = value < 0 if relation == "<" else value <= 0
    return literal(yes if take else no, x)


def inspect(seed, n):
    args = generate(seed, n)
    assert type(args) is tuple and len(args) == 2 and args == generate(seed, n)
    assert type(args[0]) is int and args[0] == n and 0 <= n <= 10**15
    outer = args[1]
    guards = []
    # All leaves in this schema are constant, so the expression degree is zero.
    assert validate(outer, guards) == (7, 4)
    assert len(guards) == len(set(guards)) == 3
    wood = outer[5]
    rim = wood[6]
    assert outer[:4] == ("if", "<=", 4, 4 * (1 - n)) and outer[6] == 0
    assert wood[:4] == ("if", "<", 4, 4 * (1 - n))
    assert rim[:5] == ("if", "<", 0, 2, 1 - n)
    assert 6 <= wood[5] <= 12 and 17 <= rim[5] <= 25 and 13 <= rim[6] <= 16
    centre = (n - 1)**2
    assert 0 <= centre - wood[4] <= centre - outer[4] <= max(1, n)**2
    return outer


def interval(n, square_limit):
    if square_limit < 0:
        return n // 2, n // 2
    reach = isqrt(square_limit)
    # Solve -reach <= 2*x - (n-1) <= reach for integer x.
    return max(0, (n - reach) // 2), min(n, (n - 1 + reach) // 2 + 1)


def check_large(seed, n):
    outer = inspect(seed, n)
    inner = outer[5]
    rim = inner[6]
    a, b = interval(n, (n - 1)**2 - outer[4])
    c, d = interval(n, (n - 1)**2 - inner[4] - 1)
    assert 0 < a < b < n and a <= c <= d <= b
    points = {0, n - 1}
    for boundary in (a, b, c, d, n // 2):
        points.update((boundary - 1, boundary, boundary + 1))
    for x in points:
        if not a <= x < b:
            price = 0
        elif c <= x < d:
            price = inner[5]
        elif x < n // 2:
            price = rim[5]
        else:
            price = rim[6]
        assert literal(outer, x) == price
    return len(points)


def main():
    # Both exact circle boundaries belong to the rim.
    rim = ("if", "<", 0, 2, -8, 19, 15)
    wood = ("if", "<", 4, -32, 48, 9, rim)
    example = ("if", "<=", 4, -32, 28, wood, 0)
    assert [literal(example, x) for x in range(9)] == [0, 19, 19, 9, 9, 9, 15, 15, 0]
    assert direct(9, example) == 95

    # A row tangent to the inner circle has no maple. The centre is cherry.
    side = ("if", "<", 0, 2, -6, 19, 15)
    tangent = ("if", "<=", 4, -24, 20, ("if", "<", 4, -24, 36, 9, side), 0)
    assert [literal(tangent, x) for x in range(7)] == [0, 19, 19, 15, 15, 15, 0]
    assert direct(7, tangent) == 83

    for n in range(90):
        for seed in (0, 1, -n - 3, 11 * n + 5):
            expr = inspect(seed, n)
            answer = direct(n, expr)
            assert type(answer) is int
            assert answer == sum(literal(expr, x) for x in range(n))
            assert generate(seed, n) == (n, expr)
    assert len({generate(seed, 100)[1] for seed in range(8)}) > 1
    count = sum(check_large(seed, n) for seed in (-10**60, -15, 0, 3, 7, 11, 26, 51)
                for n in (10**15 - 1, 10**15))
    print("Hand layouts, 360 small totals and", count, "large samples passed.")


if __name__ == "__main__":
    main()
