"""Independent grammar, point-cost and literal billing checks."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def inspect(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 0, set()
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1, set()
    assert type(node) is tuple
    op = node[0]
    if op == "if":
        assert len(node) == 7 and node[1] in ("<", "<=", "==", "!=", ">=", ">")
        assert all(type(v) is int and abs(v) <= 10**30 for v in node[2:5])
        assert node[5] != node[6]
    else:
        assert len(node) == 3 and op in ("+", "-", "*")
    nl, hl, dl, cl = inspect(node[-2])
    nr, hr, dr, cr = inspect(node[-1])
    conditions = cl | cr
    if op == "if":
        conditions.add(node)
    degree = dl + dr if op == "*" else max(dl, dr)
    return 1 + nl + nr, 1 + max(hl, hr), degree, conditions


def validated(seed, n):
    case = generate(seed, n)
    assert type(case) is tuple and len(case) == 2 and case == generate(seed, n)
    assert type(case[0]) is int and case[0] == n
    size, depth, degree, tests = inspect(case[1])
    assert size <= 95 and depth <= 24 and degree <= 8
    assert 2 <= len(tests) <= 6 and any(rule[2] != 0 for rule in tests)
    return case[1]


def point(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    op = node[0]
    if op == "if":
        _, relation, a, b, c, yes, no = node
        v = (a * x + b) * x + c
        choose = {"<": v < 0, "<=": v <= 0, "==": v == 0,
                  "!=": v != 0, ">=": v >= 0, ">": v > 0}
        return point(yes if choose[relation] else no, x)
    left, right = point(node[1], x), point(node[2], x)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op == "*"
    return left * right


def marginal_bill(n, expr, x):
    # Difference two cumulative discount balances. Obtain the closing
    # reading by pairing the first and last terms of the progression.
    _, (_, tariff, units), (_, discount, eligible) = expr
    first, rise = units[1], units[2][1]
    quota = eligible[6][6][2]
    use = first + x * rise
    closing = (x + 1) * (first + use) // 2
    opening = closing - use
    discounted = max(0, closing - quota) - max(0, opening - quota)
    rate = tariff[5] if n // 3 <= x < n - n // 3 else tariff[6]
    return rate * use + discount * discounted


def check_short():
    count = 0
    for seed in range(-16, 17):
        for n in (0, 1, 2, 3, 9, 10, 11, 17, 30, 47, 66):
            expr = validated(seed, n)
            expected = sum(point(expr, x) for x in range(n))
            got = direct(n, expr)
            assert type(got) is int and got == expected, (seed, n, expected, got)
            count += 1

    # Exactly 1000 Wh after ten intervals. The next 111 Wh all qualify.
    assert direct(*generate(0, 3)) == 91*120 + 93*165 + 95*120
    assert point(validated(0, 11), 10) == 111 * (120 - 10)
    # A separate interval starts at 2100 Wh and ends at 2295 Wh.
    assert point(validated(1, 30), 14) == 195*181 - 45*17
    return count


def check_long():
    n = 10**15
    lo, hi = n // 3, n - n // 3
    # Even the lowest initial draw reaches the largest quota in 44 intervals.
    samples = (*range(46), lo-1, lo, lo+1, n//2, hi-1, hi, hi+1, n-1)
    for seed in (-10**20, -5, 0, 1, 51, 10**20):
        expr = validated(seed, n)
        for x in samples:
            assert point(expr, x) == marginal_bill(n, expr, x), (seed, x)


if __name__ == "__main__":
    small = check_short()
    check_long()
    print(f"Passed {small} direct comparisons and independent large-point checks.")
