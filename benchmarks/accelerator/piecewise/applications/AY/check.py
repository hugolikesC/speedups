"""Check the renewal schedule against literal expressions and daily fees."""

from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def shape(node, conditions):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple
    if node[0] == "if":
        assert len(node) == 7 and node[1] in ("<", "<=", "==", "!=", ">=", ">")
        assert all(type(v) is int and abs(v) <= 10**30 for v in node[2:5])
        assert node[5] != node[6]
        conditions.add(node[:5])
    else:
        assert len(node) == 3 and node[0] in ("+", "-", "*")
    lc, lh, ld = shape(node[-2], conditions)
    rc, rh, rd = shape(node[-1], conditions)
    return 1 + lc + rc, 1 + max(lh, rh), ld + rd if node[0] == "*" else max(ld, rd)


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        value = a * x * x + b * x + c
        condition = {"<": value < 0, "<=": value <= 0, "==": value == 0,
                     "!=": value != 0, ">=": value >= 0, ">": value > 0}[op]
        return literal(yes if condition else no, x)
    left, right = literal(node[1], x), literal(node[2], x)
    if node[0] == "*":
        return left * right
    return left + right if node[0] == "+" else left - right


def checked(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and result == generate(seed, n)
    count, expr = result
    assert type(count) is int and count == n
    conditions = set()
    size, height, degree = shape(expr, conditions)
    assert size <= 95 and height <= 24 and degree <= 8
    assert len(conditions) == 3 and any(rule[2] for rule in conditions)
    return expr


def main():
    horizon = 10**15
    cap_hits = set()
    for seed in range(24):
        expr = checked(seed, horizon)
        _, (_, quantity, price), fee = expr
        early_end = -price[4]
        due = -fee[4]
        increment = 2 * fee[6][5][1]
        cap = fee[6][6]

        # Accumulate successive daily charges until reaching the cap.
        fees = [0]
        while fees[-1] < cap:
            charged = fees[-1] + increment * len(fees)
            fees.append(min(cap, charged))
        cap_hits.add(charged == cap)
        capped = due + len(fees) - 1
        assert 0 < early_end < due < capped < 64
        for day in (0, early_end - 1, early_end, due, due + 1, capped - 1,
                    capped, capped + 1, horizon // 2, horizon - 1):
            rate = price[5] if day < early_end else price[6]
            late_fee = fees[max(0, day - due)] if day < capped else cap
            assert literal(expr, day) == quantity * rate + late_fee

        for n in (0, 1, early_end - 1, early_end, early_end + 1, due, due + 1,
                  due + 2, capped - 1, capped, capped + 1, capped + 2, 65):
            tree = checked(seed, n)
            assert tree == expr
            actual = direct(n, tree)
            assert type(actual) is int
            assert actual == sum(literal(tree, x) for x in range(n)), (seed, n)
    assert cap_hits == {False, True}


if __name__ == "__main__":
    main()
