"""Validate the warranty tree and check the batch arithmetic independently."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def shape(node, rules):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 0, 1, 1
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        _, op, a, b, c, left, right = node
        assert type(op) is str and op in ("<", "<=", "==", "!=", ">=", ">")
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        assert left != right
        rules.append(node)
    else:
        op, left, right = node
        assert op in ("+", "-", "*")
    dl, hl, nl = shape(left, rules)
    dr, hr, nr = shape(right, rules)
    degree = dl + dr if node[0] == "*" else max(dl, dr)
    return degree, 1 + max(hl, hr), 1 + nl + nr


def checked_tree(seed, n):
    data = workload.generate(seed, n)
    assert type(data) is tuple and data == workload.generate(seed, n)
    count, expr = data
    assert type(count) is int and count == n and 0 <= count <= 10**15
    rules = []
    degree, depth, size = shape(expr, rules)
    assert degree <= 8 and depth <= 24 and size <= 95
    assert len(set(rules)) == len(rules) == 3
    assert any(rule[2] != 0 for rule in rules)
    return expr


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        k = a * x * x + b * x + c
        take = {"<": k < 0, "<=": k <= 0, "==": k == 0,
                "!=": k != 0, ">=": k >= 0, ">": k > 0}
        return literal(yes if take[op] else no, x)
    left, right = literal(node[1], x), literal(node[2], x)
    if node[0] == "+":
        return left + right
    if node[0] == "-":
        return left - right
    assert node[0] == "*"
    return left * right


def check_large(seed):
    n = 10**15
    expr = checked_tree(seed, n)
    _, volume, rate = expr
    _, _, a, b, c, affected, normal = rate

    def test(x):
        return (a * x + b) * x + c

    # The affected interval straddles the midpoint. Locate each change
    # from the sign, independently of the square root in the baseline.
    def crossing(lo, hi):
        left = test(lo) <= 0
        assert left != (test(hi) <= 0)
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if (test(mid) <= 0) == left:
                lo = mid
            else:
                hi = mid
        return hi

    first = crossing(0, n // 2)
    last = crossing(n // 2, n - 1) - 1
    ramp = -volume[4]
    covered = -affected[2][4]
    assert test(first) == test(last) == 0
    assert 0 < ramp < first < covered < last < n - 1
    assert last - covered + 1 == (last - first + 1) // 2
    assert normal < literal(rate, covered) < literal(rate, first)
    points = {0, 1, n // 2, n - 1}
    for cut in (ramp, first, covered, last):
        points.update((cut - 1, cut, cut + 1))
    for x in points:
        actual = workload._budget((x,), expr)
        assert type(actual) is int and actual == literal(expr, x), (seed, x)


def check():
    for seed in (-27, -19, 0, 1, 2, 5, 8, 13, 55, 1234, 2**83 + 1):
        for n in range(25):
            expr = checked_tree(seed, n)
            expected = sum(literal(expr, x) for x in range(n))
            got = workload.direct(n, expr)
            assert type(got) is int and got == expected, (seed, n, got, expected)
            if n == 1:
                # Coincident endpoints form a singleton with no supplier credit.
                assert expr[2][2:5] == (1, 0, 0)
                assert got == expr[1][5][1] * expr[2][5][1]
        check_large(seed)


if __name__ == "__main__":
    check()
