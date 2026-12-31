"""Check nested ranges and independently build journeys one leg at a time."""

import sys
from pathlib import Path
from operator import add, mul, sub

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(bounds, expr):
    operations = {"+": add, "-": sub, "*": mul}

    def value(node, positions):
        if type(node) is int:
            return node
        if node[0] == "var":
            return positions[node[1]]
        op, a, b = node
        return operations[op](value(a, positions), value(b, positions))

    def descend(prefix):
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        limit = bounds[len(prefix)]
        stop = limit[0] + sum(c * x for c, x in zip(limit[1:], prefix))
        return sum(descend(prefix + (index,)) for index in range(stop))

    return descend(())


def journey_total(n, expr):
    # Extend from each boarding station, adding a dwell only when the
    # passenger stays on board for another leg.
    initial = expr[1][2][1]
    increment = 2 * expr[1][2][2][1]
    pause = expr[2][1]
    runs = [initial + increment * i for i in range(n)]
    answer = 0
    for origin in range(n):
        seconds = 0
        for leg in range(origin, n):
            if leg > origin:
                seconds += pause
            seconds += runs[leg]
            answer += seconds
    return answer


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 0
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and node[1] in (0, 1)
        return 1, 1, 1
    op, a, b = node
    assert op in ("+", "-", "*")
    na, ha, da = shape(a)
    nb, hb, db = shape(b)
    return 1 + na + nb, 1 + max(ha, hb), da + db if op == "*" else max(da, db)


def check():
    # Three legs of 90, 94 and 98 seconds. A through stop takes 20.
    hand = 90 + 94 + 98 + 204 + 212 + 322
    assert direct(*generate(0, 3)) == hand == 1020
    profiles = set()
    for seed in (-123456789, -1, 0, 1, 7, 8, 32, 1 << 75, *range(11, 256, 11)):
        profile = generate(seed, 0)[1]
        profiles.add(profile)
        nodes, depth, degree = shape(profile)
        assert nodes <= 63 and depth <= 24 and degree == 2
        for n in range(9):
            bounds, expr = generate(seed, n)
            assert (bounds, expr) == generate(seed, n)
            assert bounds == ((n,), (1, 1)) and expr == profile
            answer = direct(bounds, expr)
            assert type(answer) is int
            assert answer == evaluate(bounds, expr) == journey_total(n, expr)
    assert len(profiles) >= 20
    # Generation only. Do not evaluate this input.
    huge_bounds, huge_expr = generate(32, 10**12)
    assert huge_bounds == ((10**12,), (1, 1)) and huge_expr == generate(32, 0)[1]


if __name__ == "__main__":
    check()
    print("Passed 279 tiny inputs, the hand example and a large generation check.")
