"""Check the maintenance reserve using exact arithmetic only."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def inspect_tree(expr, guards):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1, 0
    if type(expr) is str:
        assert expr == "x"
        return 1, 1, 1
    assert type(expr) is tuple and expr and type(expr[0]) is str
    op = expr[0]
    if op == "if":
        assert len(expr) == 7
        _, test, a, b, c, left, right = expr
        assert type(test) is str and test in ("<", "<=", "==", "!=", ">=", ">")
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        assert left != right
        guards.append(expr)
    else:
        assert len(expr) == 3 and op in ("+", "-", "*")
        _, left, right = expr
    nl, dl, kl = inspect_tree(left, guards)
    nr, dr, kr = inspect_tree(right, guards)
    return nl + nr + 1, max(dl, dr) + 1, kl + kr if op == "*" else max(kl, kr)


def literal(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, op, a, b, c, yes, no = expr
        q = a * x * x + b * x + c
        tests = {"<": q < 0, "<=": q <= 0, "==": q == 0,
                 "!=": q != 0, ">=": q >= 0, ">": q > 0}
        return literal(yes if tests[op] else no, x)
    left = literal(expr[1], x)
    right = literal(expr[2], x)
    if expr[0] == "+":
        return left + right
    if expr[0] == "-":
        return left - right
    return left * right


def checked(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert type(result[0]) is int and result[0] == n and 0 <= n <= 10**15
    assert generate(seed, n) == result
    expr = result[1]
    guards = []
    nodes, depth, degree = inspect_tree(expr, guards)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    assert len(set(guards)) == len(guards) == 3
    assert expr[0] == "+" and expr[1][0] == "*"
    daily, first = expr[1][1:]
    start = daily[1]
    assert daily == ("+", start, "x") and 20 <= start <= 50
    later, invoice = first[6], expr[2]
    assert first[:4] == ("if", "<", 1, 2 * start - 1)
    assert later[:4] == ("if", ">=", 1, 2 * start - 1)
    assert invoice == ("if", "==", 0, 1, 1 - n, invoice[5], 0)
    assert -15000 <= invoice[5] <= -5000
    assert 2 <= first[5] <= 5 and 7 <= later[6] <= 11 and 13 <= later[5] <= 20
    forecast = start * n + n * (n - 1) // 2
    assert first[4] in {-2 * (forecast * p // 100) for p in range(20, 31)}
    assert later[4] in {-2 * (forecast * p // 100) for p in range(62, 75)}
    return expr


def check_large(seed):
    n = 10**15
    expr = checked(seed, n)
    start = expr[1][1][1]
    first = expr[1][2]
    later = first[6]
    covered, heavy = -first[4] // 2, -later[4] // 2

    def opening(day):
        return start * day + day * (day - 1) // 2

    def transition(meter):
        lo, hi = 0, n
        while lo < hi:
            mid = (lo + hi) // 2
            if opening(mid) >= meter:
                hi = mid
            else:
                lo = mid + 1
        return lo

    low, high = transition(covered), transition(heavy)
    assert 1 < low < high < n - 2
    for day in (0, low - 1, low, low + 1, n // 2, high - 1, high, high + 1, n - 2, n - 1):
        rate = first[5] if day < low else later[6] if day < high else later[5]
        cost = (start + day) * rate
        if day == n - 1:
            cost += expr[2][5]
        assert literal(expr, day) == cost


def main():
    # Opening meters 0, 38, 77, 117 and 158 cross 60 and 132 bundles.
    sample = checked(0, 5)
    assert [literal(sample, day) for day in range(5)] == [76, 78, 400, 410, -13828]
    assert direct(5, sample) == -12864
    seeds = (-10**30, -17, -1, 0, 1, 23, 10**30)
    small = [(seed, n) for seed in seeds for n in range(51)]
    small.extend((seed, abs(seed) // 4) for seed in range(-128, 128) if seed not in seeds)
    for seed, n in small:
        expr = checked(seed, n)
        actual = direct(n, expr)
        assert type(actual) is int
        assert actual == sum(literal(expr, day) for day in range(n))
        assert generate(seed, n) == (n, expr)

    # The first day exactly on a cutoff must already use the new rate.
    at_standard = checked(1, 8)
    assert at_standard[1][2][4] == -2 * 61
    assert literal(at_standard, 2) == 32 * 10
    at_heavy = checked(-10**30, 10)
    assert at_heavy[1][2][6][4] == -2 * 343
    assert literal(at_heavy, 7) == 53 * 15
    for seed in seeds:
        check_large(seed)
    print(f"Passed hand example, {len(small)} small totals, both ties and 70 large point checks.")


if __name__ == "__main__":
    main()
