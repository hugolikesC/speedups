"""Check the generated query independently against booking arithmetic."""

from itertools import product
from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


COMPARE = {"==": eq, "<": lt, "<=": le, ">": gt, ">=": ge, "!=": ne}
ARITHMETIC = {"+": add, "-": sub, "*": mul}


def field(k):
    return type(k) is int and 0 <= k < 4


def expression_shape(node, used):
    if type(node) is int:
        assert -1_000_000 <= node <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, x, y = node
    assert type(op) is str
    if op == "col":
        assert type(x) is int and 0 <= x < 4 and field(y)
        used.add(x)
        return 1, 1, 1
    assert op in ARITHMETIC
    a, b, c = expression_shape(x, used)
    d, e, f = expression_shape(y, used)
    return 1 + a + d, 1 + max(b, e), c * f if op == "*" else c + f


def validate(seed, n):
    query = generate(seed, n)
    assert type(query) is tuple and len(query) == 4
    assert query == generate(seed, n)
    tables, edges, group, expr = query
    assert type(tables) is tuple and len(tables) == 4
    sizes = (n, (3 * n + 3) // 4, n, (n + 1) // 2)
    for table, size in zip(tables, sizes):
        assert type(table) is tuple and len(table) == size
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1_000_000 <= x <= 1_000_000 for x in row)
    assert type(edges) is tuple and len(edges) == 3
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        assert type(parent) is int and 0 <= parent < child
        assert field(a) and field(b) and type(op) is str
        assert op in COMPARE or op == "*"
    assert {edge[2] for edge in edges} == {"<=", "=="}
    assert field(group) and group == 0
    used = set()
    nodes, depth, terms = expression_shape(expr, used)
    assert nodes <= 95 and depth <= 32 and terms == 6
    assert used == {0, 1, 2, 3}
    loads, trucks, drivers, crews = tables
    assert {r[0] for r in loads} == {r[0] for r in crews}
    assert {r[1] for r in trucks} == {r[0] for r in drivers}
    assert max(r[1] for r in loads) <= max(r[0] for r in trucks)
    return query


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, x, y = node
    if op == "col":
        return rows[x][y]
    return ARITHMETIC[op](evaluate(x, rows), evaluate(y, rows))


def exhaustive(tables, edges, group, expr):
    assert max(map(len, tables)) <= 16
    results = {}
    for rows in product(*tables):
        ok = all(op == "*" or COMPARE[op](rows[p][a], rows[i][b])
                 for i, (p, a, op, b) in enumerate(edges, 1))
        (venue, kg, km, budget), (capacity, fleet, fee, rate), driver, crew = rows
        eligible = capacity >= kg and driver[0] == fleet and crew[0] == venue
        assert ok == eligible
        if not ok:
            continue
        # Price the outward and return journeys separately from fixed charges.
        outbound = km * rate + km * driver[3]
        truck_and_driver = fee + driver[1] * driver[2] + outbound + outbound
        unloading = crew[1] * (crew[2] * crew[3])
        margin = budget - truck_and_driver - unloading
        assert evaluate(expr, rows) == margin
        assert rows[0][group] == venue
        count, total = results.get(venue, (0, 0))
        results[venue] = count + 1, total + margin
    return tuple((k, *results[k]) for k in sorted(results))


def main():
    for seed in (0, 1, 2, 71):
        for n in (1, 4, 9, 13):
            query = validate(seed, n)
            result = exhaustive(*query)
            assert len(result) == (n + 7) // 8
            assert sum(count for _, count, _ in result) >= n

    # Duplicate 2-tonne trucks, an exact payload tie, a mismatched fleet
    # and a venue with two equal and opposite booking margins.
    fixture = (
        ((7, 2000, 100, 78000), (2, 2000, 50, 70000), (5, 3000, 30, 88000)),
        ((2000, 19, 12000, 45), (1500, 20, 6000, 35), (2000, 19, 12000, 45)),
        ((19, 10, 2800, 10), (20, 9, 2500, 9)),
        ((7, 3, 2, 4000), (2, 2, 3, 3500), (5, 2, 2, 3200), (7, 3, 2, 5000)),
    )
    assert exhaustive(fixture, *query[1:]) == ((2, 2, 7000), (7, 4, 0))
    validate(37, 8192)
    print("16 tiny queries, the duplicate and cancellation fixture, and n=8192 passed.")


if __name__ == "__main__":
    main()
