"""Check the generated syntax and two independent ways to count overages."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def shape(node, tests):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        _, relation, a, b, c, left, right = node
        assert relation in ("<", "<=", "==", "!=", ">=", ">")
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        assert left != right
        tests.add(node)
    else:
        op, left, right = node
        assert op in ("+", "-", "*")
    ln, lh, ld = shape(left, tests)
    rn, rh, rd = shape(right, tests)
    degree = ld + rd if node[0] == "*" else max(ld, rd)
    return 1 + ln + rn, 1 + max(lh, rh), degree


def checked(seed, n):
    pair = generate(seed, n)
    assert type(pair) is tuple and len(pair) == 2
    length, tree = pair
    assert type(length) is int and length == n and 0 <= n <= 10**15
    assert pair == generate(seed, n)
    tests = set()
    nodes, depth, degree = shape(tree, tests)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    assert len(tests) == 4 and sum(t[2] != 0 for t in tests) == 2
    return tree


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, relation, a, b, c, yes, no = node
        value = a * x * x + b * x + c
        test = {"<": value < 0, "<=": value <= 0, "==": value == 0,
                "!=": value != 0, ">=": value >= 0, ">": value > 0}
        return literal(yes if test[relation] else no, x)
    op, left, right = node
    a = literal(left, x)
    b = literal(right, x)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def prefix(tree, days):
    # Count all previews in the prefix by summing an arithmetic sequence.
    _, (_, paid, rates), grant = tree
    quantity, partial = paid[6][5:]
    initial, step = quantity[1], quantity[2][1]
    allowance = partial[2]
    cutoff = -rates[4]

    def overage(length):
        count = length * (2 * initial + (length - 1) * step) // 2
        return max(0, count - allowance)

    early = overage(min(cutoff, days))
    later = overage(days) - early
    return early * rates[5] + later * rates[6] + (grant[5] if days > cutoff else 0)


def exact_boundary():
    # Days 0 through 9 use exactly 250 previews. The next ten use 450.
    daily = ("+", 16, ("*", 2, "x"))
    excess = ("-", ("*", ("+", "x", 1), ("+", 16, ("*", 1, "x"))), 250)
    charge = ("if", "<=", 1, 17, -234, 0, ("if", ">=", 1, 15, -250, daily, excess))
    rates = ("if", "<", 0, 1, -10, 1, 3)
    tree = ("+", ("*", charge, rates), ("if", "==", 0, 1, -10, -100, 0))
    assert literal(tree, 9) == 0
    assert literal(tree, 10) == 36 * 3 - 100
    assert direct(20, tree) == 450 * 3 - 100


def main():
    exact_boundary()
    small = 0
    for seed in range(24):
        for n in (0, 1, 2, 5, 9, 14, 23, 31, 48, 64):
            tree = checked(seed, n)
            value = direct(n, tree)
            assert type(value) is int
            assert value == sum(literal(tree, x) for x in range(n)) == prefix(tree, n)
            small += 1

    n = 10**15
    sampled = 0
    for seed in range(16):
        tree = checked(seed, n)
        switch = (n + 1) // 2
        assert -tree[1][2][4] == -tree[2][4] == switch
        # Even the lowest daily forecast exhausts the largest allowance
        # before day 48. Also probe near the change and at the far end.
        for x in (*range(48), switch - 1, switch, switch + 1, n - 2, n - 1):
            assert literal(tree, x) == prefix(tree, x + 1) - prefix(tree, x)
            sampled += 1
    print("Checked", small, "terms and", sampled, "points in long terms.")


if __name__ == "__main__":
    main()
