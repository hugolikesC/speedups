"""Compare the generated tree to a literal reader and independent invoice rules."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def inspect_tree(node, conditions):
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
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        assert left != right
        conditions.add(node)
    else:
        op, left, right = node
        assert op in ("+", "-", "*")
    size_l, depth_l, degree_l = inspect_tree(left, conditions)
    size_r, depth_r, degree_r = inspect_tree(right, conditions)
    degree = degree_l + degree_r if node[0] == "*" else max(degree_l, degree_r)
    return 1 + size_l + size_r, 1 + max(depth_l, depth_r), degree


def checked(seed, n):
    pair = generate(seed, n)
    assert pair == generate(seed, n)
    assert type(pair) is tuple and len(pair) == 2
    length, tree = pair
    assert type(length) is int and length == n and 0 <= length <= 10**15
    conditions = set()
    size, depth, degree = inspect_tree(tree, conditions)
    assert size <= 95 and depth <= 24 and degree <= 8
    assert len(conditions) == 3 and sum(v[2] != 0 for v in conditions) == 2
    return tree


def literal(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, relation, a, b, c, yes, no = expr
        y = a * x * x + b * x + c
        matches = {"<": y < 0, "<=": y <= 0, "==": y == 0, "!=": y != 0,
                   ">=": y >= 0, ">": y > 0}
        return literal(yes if matches[relation] else no, x)
    op, left, right = expr
    a, b = literal(left, x), literal(right, x)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def quote(tree, n):
    _, (_, (_, shops, lines), (_, price, bulk)), setup = tree
    s, p = shops[1], lines[1]
    peak = (s + n - 1) * (p + n - 1)
    middle_price = price + bulk[6][5]
    lowest = price + bulk[5]
    assert price > middle_price > lowest > 0
    return s, p, peak, price, middle_price, lowest, setup[5]


def invoice(rules, order):
    # Compare whole-card output against exact fractions of peak output,
    # independently of the coefficients stored in the conditional nodes.
    s, p, peak, price, middle, lowest, artwork = rules
    quantity = (s + order) * (p + order)
    if quantity >= 300 and 4 * quantity >= 3 * peak:
        price = lowest
    elif quantity >= 100 and 4 * quantity >= peak:
        price = middle
    return quantity * price + (artwork if order == 0 else 0)


def first_order(rules, n, minimum, quarters):
    s, p, peak = rules[:3]
    lo, hi = 0, n
    while lo < hi:
        mid = (lo + hi) // 2
        quantity = (s + mid) * (p + mid)
        if quantity >= minimum and 4 * quantity >= quarters * peak:
            hi = mid
        else:
            lo = mid + 1
    return lo


def main():
    count = 0
    for seed in range(24):
        for n in (0, 1, 2, 3, 5, 7, 9, 13, 20, 27, 31, 42, 64):
            tree = checked(seed, n)
            rules = quote(tree, n)
            total = direct(n, tree)
            assert type(total) is int
            assert total == sum(literal(tree, x) for x in range(n))
            assert total == sum(invoice(rules, x) for x in range(n))
            count += 1
    assert count >= 200

    n = 10**15
    for seed in range(16):
        tree = checked(seed, n)
        rules = quote(tree, n)
        m = first_order(rules, n, 100, 1)
        b = first_order(rules, n, 300, 3)
        assert 0 < m < b < n - 1
        for x in (0, 1, m - 1, m, m + 1, b - 1, b, b + 1, n - 2, n - 1):
            assert literal(tree, x) == invoice(rules, x), (seed, x)
    print("Checked", count, "small invoices and 16 large order schedules.")


if __name__ == "__main__":
    main()
