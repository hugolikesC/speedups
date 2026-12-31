"""Check the query against an independent itemized hotel quote."""

from itertools import product
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


OPS = {"==": eq, "<": lt, "<=": le, ">": gt, ">=": ge, "!=": ne,
       "*": lambda a, b: True}


def shape(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str and op in ("col", "+", "-", "*")
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < 4 and 0 <= b < 4
        return 1, 1, 1
    x, y, z = shape(a)
    u, v, w = shape(b)
    return 1 + x + u, 1 + max(y, v), z * w if op == "*" else z + w


def evaluate(expr, selected):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return selected[a][b]
    left = evaluate(a, selected)
    right = evaluate(b, selected)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def query(tables, edges, group, expr):
    assert len(tables[0]) <= 13
    result = {}
    for selected in product(*tables):
        if all(OPS[op](selected[p][a], selected[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            key = selected[0][group]
            count, total = result.get(key, (0, 0))
            result[key] = count + 1, total + evaluate(expr, selected)
    return result


def invoices(tables):
    inquiries, rooms, menus, equipment = tables
    result = {}
    for number, guests, hours, budget in inquiries:
        bills = []
        for seats, hotel, room, rent in rooms:
            if seats < guests:
                continue
            for property_id, meal, service, setup in menus:
                if property_id != hotel:
                    continue
                catering = meal * guests + setup + hours * service
                for room_id, gear, crew, wage in equipment:
                    if room_id == room:
                        technicians = sum(wage * hours for _ in range(crew))
                        bills.append(rent + catering + gear + technicians)
        if bills:
            result[number] = len(bills), budget * len(bills) - sum(bills)
    return result


def check(seed, n):
    data = generate(seed, n)
    assert type(data) is tuple and len(data) == 4 and data == generate(seed, n)
    tables, edges, group, expr = data
    assert type(tables) is tuple and len(tables) == 4
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    inquiries, rooms, menus, equipment = tables
    assert len(inquiries) == n and len(rooms) == (n + 3) // 4
    assert len({r[0] for r in inquiries}) == n
    hotels = {r[1] for r in rooms}
    room_ids = {r[2] for r in rooms}
    assert len(room_ids) == len(rooms)
    assert hotels == {m[0] for m in menus}
    assert room_ids == {e[0] for e in equipment}
    assert type(group) is int and group == 0
    assert type(edges) is tuple and len(edges) == 3
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert type(p) is type(a) is type(b) is int
        assert 0 <= p < i and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in OPS
    assert {e[2] for e in edges} == {"<=", "=="}
    nodes, depth, terms = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms == 7
    if n <= 13:
        assert query(*data) == invoices(tables)
    return edges, group, expr


def main():
    for seed in (1, 2, 9, 16):
        for n in (1, 4, 9, 13):
            check(seed, n)
    schema = check(47, 8192)
    tables = (
        ((10, 40, 4, 1000), (11, 41, 4, 1000), (12, 40, 6, 500)),
        ((40, 7, 100, 100), (20, 8, 91, 50)),
        ((7, 10, 20, 35), (8, 100, 120, 4)),
        ((100, 55, 1, 25), (100, 30, 0, 25), (91, 900, 1, 2)),
    )
    assert query(tables, *schema) == invoices(tables) == {10: (2, 585), 12: (2, -545)}
    print("Shapes, itemized quotes, capacity boundary and maximum generation passed")


if __name__ == "__main__":
    main()
