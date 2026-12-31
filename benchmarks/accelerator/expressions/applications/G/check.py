"""Check the price and connection rules against explicit small itineraries."""

import sys
from itertools import product
from math import prod
from operator import eq, ge, le
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 5
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    x, dx, tx = shape(a)
    y, dy, ty = shape(b)
    return x + y + 1, max(dx, dy) + 1, tx * ty if op == "*" else tx + ty


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    if op == "*":
        return x * y
    return x + y if op == "+" else x - y


def check_small(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 20_000
    operators = {"==": eq, ">=": ge, "<=": le}
    totals = {}
    for rows in product(*tables):
        if all(operators[op](rows[p][a], rows[c][b])
               for c, (p, a, op, b) in enumerate(edges, 1)):
            label = rows[0][group]
            count, cents = totals.get(label, (0, 0))
            totals[label] = count + 1, cents + evaluate(expr, rows)

    enquiries, program, seats, inbound, outbound = tables
    shows = {show: (cutoff, ready, fee) for show, cutoff, ready, fee in program}
    expected = {}
    for ref, event, adults, kids in enquiries:
        cutoff, ready, fee = shows[event]
        charges = []
        for _, show, full, concession in seats:
            if show != event:
                continue
            admission = adults * full + kids * concession + fee
            for _, arrives, adult_in, kid_in in inbound:
                if arrives > cutoff:
                    continue
                outward = adults * adult_in + kids * kid_in
                for _, leaves, adult_out, kid_out in outbound:
                    if leaves >= ready:
                        homeward = adults * adult_out + kids * kid_out
                        charges.append(admission + outward + homeward)
        if charges:
            expected[ref] = len(charges), sum(charges)
    assert totals == expected
    return totals


def validate(seed, n):
    batch = generate(seed, n)
    assert type(batch) is tuple and len(batch) == 4
    assert batch == generate(seed, n)
    tables, edges, group, expr = batch
    assert type(tables) is tuple and len(tables) == 5 and len(tables[0]) == n
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(group) is int and group == 0
    assert type(edges) is tuple and len(edges) == 4
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is int and 0 <= p < child
        assert type(a) is int and type(b) is int and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str
    assert {edge[2] for edge in edges} == {"==", ">=", "<="}
    nodes, depth, terms = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms == 7
    assert len({row[0] for row in tables[0]}) == n
    assert all(cutoff < ready for _, cutoff, ready, _ in tables[1])
    if n <= 55:
        check_small(*batch)
    return edges, group, expr


def main():
    for seed in (0, 1, 42, 234):
        for n in (1, 7, 23, 41, 55):
            validate(seed, n)
    edges, group, expr = validate(38, 8192)
    # One arrival and one return meet the limits exactly. Both alternatives
    # miss by a minute, and the second show has no feasible return.
    boundary = (
        ((7, 0, 2, 1), (8, 1, 1, 0)),
        ((0, 600, 800, 150), (1, 620, 801, 0)),
        ((0, 0, 1000, 500), (0, 1, 2000, 1000)),
        ((0, 600, 400, 200), (1, 601, 400, 200)),
        ((0, 800, 500, 250), (1, 799, 500, 250)),
    )
    assert check_small(boundary, edges, group, expr) == {7: (1, 4900)}
    print("Passed 20 small itinerary comparisons, time boundaries and n=8192 generation.")


if __name__ == "__main__":
    main()
