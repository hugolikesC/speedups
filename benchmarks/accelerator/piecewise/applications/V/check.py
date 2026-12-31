"""Compare literal, scheduled and directly accumulated nightly charges."""

import operator
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _schedule, direct, generate


BINARY = {"+": operator.add, "-": operator.sub, "*": operator.mul}
TEST = {"<": operator.lt, "<=": operator.le, ">": operator.gt,
        ">=": operator.ge, "==": operator.eq, "!=": operator.ne}


def validate(node, guards):
    if type(node) is int:
        assert -10**6 <= node <= 10**6
        return 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and node and type(node[0]) is str
    op = node[0]
    if op == "if":
        assert len(node) == 7 and type(node[1]) is str and node[1] in TEST
        assert all(type(v) is int and abs(v) <= 10**30 for v in node[2:5])
        assert node[5] != node[6]
        guards.append(node)
    else:
        assert op in BINARY and len(node) == 3
    ln, lh, ld = validate(node[-2], guards)
    rn, rh, rd = validate(node[-1], guards)
    degree = ld + rd if op == "*" else max(ld, rd)
    return 1 + ln + rn, 1 + max(lh, rh), degree


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        selected = yes if TEST[op](a * x**2 + b * x + c, 0) else no
        return literal(selected, x)
    op, left, right = node
    return BINARY[op](literal(left, x), literal(right, x))


def checked(seed, n):
    data = generate(seed, n)
    assert type(data) is tuple and len(data) == 2
    assert type(data[0]) is int and data[0] == n
    assert data == generate(seed, n)
    guards = []
    nodes, depth, degree = validate(data[1], guards)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    assert 2 <= len(guards) == len(set(guards)) <= 6
    assert any(guard[2] != 0 for guard in guards)
    return data[1]


def scheduled(plan, x):
    # Use the original calendar and meter readings without quadratic tests.
    kw, count, hours, extended, base, peak, festival, winter = plan
    if x in range(festival[0], festival[1] + 1):
        hours = extended
    kwh = kw * min(x + 1, count) * hours
    return kwh * (peak if x in range(winter[0], winter[1] + 1) else base)


def check():
    for i in range(256):
        seed, n = i * 37 - 185, i % 96
        expr = checked(seed, n)
        plan = _schedule(seed, n)
        charges = [literal(expr, x) for x in range(n)]
        assert charges == [scheduled(plan, x) for x in range(n)], (seed, n)
        result = direct(n, expr)
        assert type(result) is int and result == sum(charges), (seed, n)

    for n in (10**15 - 1, 10**15):
        for seed in (-7, 0, 1, 2, 380):
            expr = checked(seed, n)
            plan = _schedule(seed, n)
            count, (f, g), (a, b) = plan[1], plan[6], plan[7]
            assert 0 < count < f < a < g < b < n - 1
            days = {0, 1, n // 2, n - 2, n - 1}
            for boundary in (count - 1, f, g, a, b):
                days.update((boundary - 1, boundary, boundary + 1))
            for x in days:
                assert literal(expr, x) == scheduled(plan, x), (seed, n, x)
    print("Passed 256 small runs and ten large schedules at sampled nights.")


if __name__ == "__main__":
    check()
