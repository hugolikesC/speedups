"""Validate the snowplow workload against an independent dispatch calculation."""

import operator
import random
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1, set()
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < 4 and 0 <= b < 4
        return 1, 1, 1, {a}
    assert op in ("+", "-", "*")
    n, d, t, left = shape(a)
    m, e, u, right = shape(b)
    return 1 + n + m, 1 + max(d, e), (t * u if op == "*" else t + u), left | right


def validate(seed, n):
    data = generate(seed, n)
    assert type(data) is tuple and len(data) == 4 and data == generate(seed, n)
    tables, edges, group, expr = data
    assert type(tables) is tuple and len(tables) == 4
    assert tuple(map(len, tables)) == (n, n, n, (n + 15) // 16)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    assert type(edges) is tuple and len(edges) == 3
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        assert type(parent) is type(a) is type(b) is int
        assert 0 <= parent < i and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str
    assert edges == ((0, 1, ">=", 0), (0, 2, "<=", 0), (0, 0, "==", 0))
    assert type(group) is int and group == 0
    nodes, depth, terms, used = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms == 12 and used == {0, 1, 2, 3}
    yards = {row[0] for row in tables[3]}
    assert len(yards) == len(tables[3]) and all(t[0] in yards for t in tables[0])
    return data


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return x + y
    return x - y if op == "-" else x * y


def literal(tables, edges, group, expr):
    compare = {">=": operator.ge, "<=": operator.le, "==": operator.eq}
    assert prod(map(len, tables)) <= 10000
    out = {}
    for rows in product(*tables):
        if all(compare[op](rows[p][a], rows[i][b]) for i, (p, a, op, b) in enumerate(edges, 1)):
            label = rows[0][group]
            n, cents = out.get(label, (0, 0))
            out[label] = n + 1, cents + evaluate(expr, rows)
    return tuple((key, *out[key]) for key in sorted(out))


def dispatch(tables):
    trucks, routes, drivers, depots = tables
    result = []
    for depot, salt_price, loading, travel in sorted(depots):
        count = balance = 0
        for yard, capacity, grade, truck_rate in trucks:
            if yard != depot:
                continue
            for licence, wage, fee, checkin in drivers:
                if licence < grade:
                    continue
                for kg, clearing, transfer, budget in routes:
                    if kg > capacity:
                        continue
                    duration = loading + travel + clearing + transfer + travel
                    vehicle = duration * truck_rate
                    payroll = (checkin + duration) * wage + fee
                    count += 1
                    balance += budget - payroll - vehicle - kg * salt_price
        if count:
            result.append((depot, count, balance))
    return tuple(result)


def main():
    state = random.getstate()
    for seed in (0, 7, 123, 9741):
        for n in (1, 2, 5, 8, 17):
            data = validate(seed, n)
            assert literal(*data) == dispatch(data[0])

    _, edges, group, expr = validate(21, 8192)
    # Equality at both admission limits. Two matching budgets straddle a
    # cost of 39,500 cents, and each matching truck counts independently.
    trial = (
        ((101, 2400, 2, 150),) * 2 + ((106, 1300, 2, 100),),
        ((2400, 40, 10, 39000), (2400, 40, 10, 40000), (2401, 40, 10, 42000)),
        ((2, 50, 1000, 10), (1, 40, 500, 5)),
        ((101, 10, 10, 5), (106, 18, 12, 22)),
    )
    assert literal(trial, edges, group, expr) == dispatch(trial) == ((101, 4, 0),)
    assert random.getstate() == state
    print("20 small fleets, boundary conditions and maximum-size generation passed.")


if __name__ == "__main__":
    main()
