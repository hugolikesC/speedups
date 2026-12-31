"""Check the query contract and compare tiny reports with direct clinic pricing."""

from itertools import product
from math import prod
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


OPS = {"==": operator.eq, ">=": operator.ge, "<=": operator.le}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1, set()
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 4
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1, {a}
    assert op in ARITH
    na, da, ta, ia = shape(a)
    nb, db, tb, ib = shape(b)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb, ia | ib


def validate(seed, n):
    case = generate(seed, n)
    assert type(case) is tuple and len(case) == 4 and case == generate(seed, n)
    tables, edges, group, expr = case
    assert type(tables) is tuple and len(tables) == 4
    assert tuple(map(len, tables)) == (n, (n + 6) // 7, (n + 2) // 3, (n + 31) // 32)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(edges) is tuple and len(edges) == 3
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        assert type(parent) is int and 0 <= parent < i
        assert type(a) is int and 0 <= a < 4
        assert type(b) is int and 0 <= b < 4
        assert type(op) is str and op in OPS
    assert {edge[2] for edge in edges} == set(OPS)
    assert type(group) is int and group == 1
    nodes, depth, terms, sources = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms == 7 and sources == set(range(4))
    windows, courts, clinics, coaches = tables
    assert {r[0] for r in windows} == {r[1] for r in courts}
    assert all(
        0 <= day < 7 and minutes >= 0 and minutes % 5 == 0
        for _, day, minutes, _ in windows
    )
    assert all(m > 0 and p > 0 and fee > discount >= 0 for m, p, fee, discount in clinics)
    assert all(limit > 0 and rate > 0 and prep >= 0 for _, limit, rate, prep in coaches)
    return case


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    return ARITH[op](evaluate(a, rows), evaluate(b, rows))


def compare(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    direct, query = {}, {}
    for rows in product(*tables):
        evening, court, clinic, coach = rows
        minutes, players, price, discount = clinic
        eligible = evening[0] == court[1] and minutes <= evening[2] and players <= coach[1]
        accepted = all(
            OPS[op](rows[p][a], rows[i][b]) for i, (p, a, op, b) in enumerate(edges, 1)
        )
        assert accepted == eligible
        if eligible:
            ticket_sales = price * players - players * discount
            per_minute = court[2] + coach[2]
            overhead = evening[3] + court[3] + coach[3] * coach[2]
            margin = ticket_sales - per_minute * minutes - overhead
            charge = evaluate(expr, rows)
            assert charge == margin
            direct.setdefault(evening[1], []).append(margin)
            count, total = query.get(rows[0][group], (0, 0))
            query[rows[0][group]] = count + 1, total + charge
    assert query == {day: (len(xs), sum(xs)) for day, xs in direct.items()}
    return query


def main():
    for seed in (0, 1, 12, 73):
        for n in (1, 7, 21, 33):
            compare(*validate(seed, n))
    _, edges, group, expr = validate(17, 8192)

    # The two matching courts have opposite margins. A shorter evening,
    # a different park and a coach one player short must all be excluded.
    hand = (
        ((10, 3, 60, 50), (10, 6, 59, 50)),
        ((1, 10, 20, 100), (2, 10, 18, 20), (3, 11, 18, 20)),
        ((60, 4, 1200, 100),),
        ((11, 4, 45, 10), (12, 3, 45, 10)),
    )
    assert compare(hand, edges, group, expr) == {3: (2, 0)}
    for invalid in (0, -1, 8193, True, 1.5):
        try:
            generate(1, invalid)
        except ValueError:
            continue
        raise AssertionError("invalid size accepted")
    print("Tiny reports, boundary checks and large input validation passed")


if __name__ == "__main__":
    main()
