"""Compare the invoice loop with a literal tree reader and independent cuts."""

from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(node, conditions):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and node and type(node[0]) is str
    if node[0] == "if":
        assert len(node) == 7
        _, relation, a, b, c, yes, no = node
        assert type(relation) is str and relation in (">=", ">", "==")
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        assert yes != no
        conditions.append(node)
    else:
        assert len(node) == 3 and node[0] in ("+", "*")
    nl, dl, kl = validate(node[-2], conditions)
    nr, dr, kr = validate(node[-1], conditions)
    degree = kl + kr if node[0] == "*" else max(kl, kr)
    return nl + nr + 1, max(dl, dr) + 1, degree


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, relation, a, b, c, yes, no = node
        q = (a * x + b) * x + c
        hit = {">=": q >= 0, ">": q > 0, "==": q == 0}[relation]
        return literal(yes if hit else no, x)
    left, right = literal(node[1], x), literal(node[2], x)
    return left + right if node[0] == "+" else left * right


def inspect(seed, n):
    args = generate(seed, n)
    assert type(args) is tuple and len(args) == 2 and args == generate(seed, n)
    assert type(args[0]) is int and args[0] == n and 0 <= n <= 10**15
    expr = args[1]
    conditions = []
    nodes, depth, degree = validate(expr, conditions)
    assert nodes <= 95 and depth <= 24 and degree == 2
    assert len(conditions) == len(set(conditions)) == 3
    rate, frame, proof = conditions
    area = expr[1][1]
    assert expr == ("+", ("*", area, rate), ("+", frame, proof))
    width, height = area[1][1], area[2][1]
    assert 8 <= width <= 12 and 13 <= height <= 19
    assert area == ("*", ("+", width, "x"), ("+", height, "x"))
    assert rate[:4] == ("if", ">=", 0, 1)
    assert -rate[4] in {(p*n + 9) // 10 for p in range(4, 8)}
    assert 4 <= rate[6] <= 9 and 3 <= rate[5] - rate[6] <= rate[6]
    assert frame[:4] == ("if", ">", 1, width + height)
    assert width * height - frame[4] in (300, 400, 500, 600)
    assert 3200 <= frame[6] <= 5600 and 1300 <= frame[5] - frame[6] <= 2200
    assert proof[:5] == ("if", "==", 0, 1, 0) and proof[6] == 0
    assert 3500 <= proof[5] <= 7500
    return expr


def check_large(seed, n):
    expr = inspect(seed, n)
    area, rate = expr[1][1:]
    frame, setup = expr[2][1:]
    w, h = area[1][1], area[2][1]
    cap = w*h - frame[4]
    # The largest standard panel satisfies (2x+w+h)^2 <= 4*cap+(w-h)^2.
    last_standard = (isqrt(4 * cap + (w - h)**2) - w - h) // 2
    first_island = -rate[4]
    assert 0 < last_standard < first_island < n - 1
    points = (0, 1, last_standard - 1, last_standard, last_standard + 1,
              first_island - 1, first_island, first_island + 1, n - 2, n - 1)
    for x in points:
        tiles = x*x + (w + h)*x + w*h
        printing = tiles * (rate[5] if x >= first_island else rate[6])
        hardware = frame[6] if x <= last_standard else frame[5]
        expected = printing + hardware + (setup[5] if x == 0 else 0)
        assert literal(expr, x) == expected


def main():
    # The first island has exactly 300 tiles. Its frame is still standard.
    area = ("*", ("+", 10, "x"), ("+", 15, "x"))
    rate = ("if", ">=", 0, 1, -5, 9, 5)
    frame = ("if", ">", 1, 25, -150, 5800, 4000)
    proof = ("if", "==", 0, 1, 0, 6000, 0)
    example = ("+", ("*", area, rate), ("+", frame, proof))
    assert [literal(example, x) for x in (0, 4, 5, 6, 7)] == [10750, 5330, 6700, 8824, 9166]
    assert direct(8, example) == sum(literal(example, x) for x in range(8)) == 55840

    for n in range(80):
        for seed in (0, 11, n + 50, -n - 101, 10**80 + n):
            expr = inspect(seed, n)
            total = direct(n, expr)
            assert type(total) is int
            assert total == sum(literal(expr, x) for x in range(n))
            assert generate(seed, n) == (n, expr)
    assert len({generate(seed, 40)[1] for seed in range(8)}) > 1
    for seed in range(-6, 10):
        for n in (10**15 - 1, 10**15):
            check_large(seed, n)
    print("Passed hand quote, 400 literal totals and 320 long-range point checks.")


if __name__ == "__main__":
    main()
