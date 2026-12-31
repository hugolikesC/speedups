"""Check the declared joins and independently balance each eligible batch."""

import os
import sys
from itertools import product

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def measure(expr, fields):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 4
        assert type(b) is int and 0 <= b < 4
        fields.add((a, b))
        return 1, 1, 1
    assert op in ("+", "-", "*")
    sa, da, ta = measure(a, fields)
    sb, db, tb = measure(b, fields)
    return sa + sb + 1, max(da, db) + 1, ta * tb if op == "*" else ta + tb


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    return x + y if op == "+" else x - y if op == "-" else x * y


def test_choice(rows, edges, group, expr):
    offer, lab, sleeve, voucher = rows
    finish, qty, price, packs = offer
    eligible = finish == lab[0] and sleeve[0] >= qty and voucher[0] <= price
    for child, (p, a, op, b) in enumerate(edges, 1):
        left, right = rows[p][a], rows[child][b]
        if not {"==": left == right, "<=": left <= right, ">=": left >= right}[op]:
            assert not eligible
            return None
    assert eligible and offer[group] == qty
    units = packs * qty
    invoice = units * lab[1] + units * lab[2] + lab[3]
    supplies = packs * sum(sleeve[1:])
    receipts = packs * price - packs * voucher[1] + packs * voucher[2]
    cents = receipts - invoice - supplies - packs * voucher[3]
    assert evaluate(expr, rows) == cents
    return qty, cents


def check(seed, n):
    args = generate(seed, n)
    assert type(args) is tuple and len(args) == 4
    assert args == generate(seed, n)
    tables, edges, group, expr = args
    assert type(tables) is tuple and len(tables) == 4
    assert tuple(map(len, tables)) == (n, (n + 3) // 4, (n + 5) // 6, (n + 7) // 8)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(group) is int and group == 1
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for c, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert all(type(x) is int for x in (p, a, b))
        assert 0 <= p < c and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in ("==", "<=", ">=")
    assert {edge[2] for edge in edges} == {"==", "<=", ">="}
    fields = set()
    nodes, depth, terms = measure(expr, fields)
    assert nodes <= 95 and depth <= 32 and 1 <= terms <= 16
    assert {i for i, _ in fields} == {0, 1, 2, 3}
    if n <= 25:
        groups = {}
        for rows in product(*tables):
            entry = test_choice(rows, edges, group, expr)
            if entry is not None:
                qty, value = entry
                count, total = groups.get(qty, (0, 0))
                groups[qty] = count + 1, total + value
        assert set(groups) == {offer[1] for offer in tables[0]}
        assert sum(count for count, _ in groups.values()) >= n


if __name__ == "__main__":
    for seed in (1, 2, 3):
        for n in (1, 4, 9, 25):
            check(seed, n)
    check(11, 8192)
    assert generate(1, 25)[0] != generate(2, 25)[0]

    # Exact thresholds, a one-cent shortfall and one print over capacity.
    _, edges, group, expr = generate(0, 1)
    lab = (1, 6, 4, 100)
    sleeve = (24, 10, 5, 5)
    voucher = (299, 50, 25, 4)
    for offer, expected in (((1, 24, 299, 10), (24, 0)),
                            ((1, 24, 299, 9), (24, -10)),
                            ((1, 24, 299, 11), (24, 10)),
                            ((1, 24, 298, 10), None),
                            ((1, 25, 299, 10), None),
                            ((2, 24, 299, 10), None)):
        assert test_choice((offer, lab, sleeve, voucher), edges, group, expr) == expected
