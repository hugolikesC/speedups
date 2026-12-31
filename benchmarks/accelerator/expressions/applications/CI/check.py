"""Compare the query with a direct festival budget calculation on tiny inputs."""

import sys
from fractions import Fraction
from itertools import product
from operator import add, eq, le, mul, sub
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def inspect(expr, used):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 4
        assert type(b) is int and 0 <= b < 4
        used.add(a)
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = inspect(a, used)
    nb, db, tb = inspect(b, used)
    return na + nb + 1, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def exhaustive(tables, edges, group, expr):
    compare = {"==": eq, "<=": le}
    arithmetic = {"+": add, "-": sub, "*": mul}

    def evaluate(node, rows):
        if type(node) is int:
            return node
        op, a, b = node
        if op == "col":
            return rows[a][b]
        return arithmetic[op](evaluate(a, rows), evaluate(b, rows))

    assert max(map(len, tables)) <= 24
    results = {}
    for rows in product(*tables):
        if all(compare[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            label = rows[0][group]
            count, total = results.get(label, (0, 0))
            results[label] = count + 1, total + evaluate(expr, rows)
    return results


def budget(tables):
    films, versions, slots, plans = tables
    prices = {key: (section, rate, fill) for key, section, rate, fill in films}
    rooms = {key: (seats - holds, fee) for seats, holds, key, fee in plans}
    reports = {}
    for required, licence, film, guest in versions:
        section, rate, percent = prices[film]
        for rent, supplement, minutes, room in slots:
            if required > minutes:
                continue
            capacity, fee = rooms[room]
            customers = Fraction(capacity * percent, 100)
            receipts = customers * (rate + supplement)
            expenses = rent + guest + licence + customers * fee
            count, cents = reports.get(section, (0, 0))
            reports[section] = count + 1, cents + receipts - expenses
    return {label: (count, cents * 100) for label, (count, cents) in reports.items()}


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 4
    assert result == generate(seed, n)
    tables, edges, group, expr = result
    assert type(tables) is tuple and len(tables) == 4
    for rows in tables:
        assert type(rows) is tuple and 1 <= len(rows) <= 16384
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    films, versions, slots, plans = tables
    assert len(films) == n == len(slots)
    assert n <= len(versions) <= 2 * n and len(plans) == (n + 3) // 4
    assert len({row[0] for row in films}) == n
    assert {v[2] for v in versions} == {row[0] for row in films}
    assert len({p[2] for p in plans}) == len(plans)
    assert {s[3] for s in slots} == {p[2] for p in plans}
    assert all(0 < f[3] <= 100 for f in films)
    assert all(0 <= p[1] < p[0] for p in plans)
    assert type(edges) is tuple and len(edges) == 3
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert all(type(x) is int for x in (p, a, b)) and type(op) is str
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4
    assert edges == ((0, 0, "==", 2), (1, 0, "<=", 2), (2, 3, "==", 2))
    assert type(group) is int and group == 1
    used = set()
    nodes, depth, terms = inspect(expr, used)
    assert nodes <= 95 and depth <= 32 and terms <= 16 and used == set(range(4))
    if n <= 12:
        assert exhaustive(*result) == budget(tables)
    return edges, group, expr


if __name__ == "__main__":
    for size in (1, 2, 4, 5, 9, 12):
        for seed in (0, 3, -81, 1181, 99791, 704231):
            check(seed, size)
    query = check(15, 8192)
    # The first presentation fits exactly. The longer one must be excluded.
    exact = (((2, 3, 1000, 50),), ((100, 5000, 2, 0), (101, 5000, 2, 6000)),
             ((2500, -100, 100, 7),), ((23, 2, 7, 100),))
    assert exhaustive(exact, *query) == budget(exact) == {3: (1, 90000)}
    # Four physical slots with two different rents have zero combined margin.
    paired = exact[2] * 2 + ((4300, -100, 100, 7),) * 2
    cancelling = exact[:2] + (paired, exact[3])
    assert exhaustive(cancelling, *query) == budget(cancelling) == {3: (4, 0)}
    print("All festival checks passed")
