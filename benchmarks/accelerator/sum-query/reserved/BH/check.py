"""Validate the expression and independently invoice each candidate loan."""

import ast
import builtins
from collections import Counter, defaultdict
from inspect import getsource
from keyword import iskeyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
    return node.value.id


def sizes(node, names):
    if isinstance(node, ast.Subscript):
        names.add(field(node))
        return 1, 1, 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    n1, d1, t1 = sizes(node.left, names)
    n2, d2, t2 = sizes(node.right, names)
    terms = t1 * t2 if isinstance(node.op, ast.Mult) else t1 + t2
    return n1 + n2 + 1, max(d1, d2) + 1, terms


def syntax():
    assert type(SOURCE) is str and SOURCE.isascii() and SOURCE.splitlines() == [SOURCE]
    assert len(SOURCE) <= 800
    statement, = ast.parse(SOURCE).body
    definition, = ast.parse(getsource(direct)).body
    returned = definition.body[-1]
    assert isinstance(statement, ast.Expr) and isinstance(returned, ast.Return)
    call = statement.value
    assert ast.dump(call) == ast.dump(returned.value)
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 5
    tables, rows = set(), set()
    for clause, want in zip(gen.generators, (None, ast.Eq, ast.NotEq, ast.Eq, ast.Eq)):
        assert not clause.is_async
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        assert row != table
        for name in (row, table):
            assert name.isidentifier() and name.isascii() and name[0].isalpha()
            assert not iskeyword(name) and not hasattr(builtins, name)
            assert name not in rows and name not in tables
        if want is None:
            assert not clause.ifs
        else:
            condition, = clause.ifs
            assert isinstance(condition, ast.Compare)
            op, = condition.ops
            right, = condition.comparators
            assert isinstance(op, want)
            assert field(condition.left) == row and field(right) in rows
        rows.add(row)
        tables.add(table)
    names = set()
    count, depth, terms = sizes(gen.elt, names)
    assert names == rows and count <= 64 and depth <= 16 and terms <= 12
    return tables


def invoice(data):
    requests = {ticket: (place, days, local) for ticket, place, days, local in data["bookings"]}
    stock = {lot: (place, cases, rent) for lot, place, cases, rent in data["lots"]}
    cleaning = {lot: minutes * wage + parts for lot, minutes, wage, parts in data["preparation"]}
    assert len(requests) == len(stock) == len(cleaning) == len(data["bookings"])
    insured_lots = defaultdict(list)
    for lot, _, fee, premium in data["policies"]:
        insured_lots[lot].append((fee, premium))
    local_total = remote_total = 0
    pairs = set()
    for ticket, _, transport, booking_fee in data["couriers"]:
        destination, days, local = requests[ticket]
        for lot, prices in insured_lots.items():
            origin, cases, rent = stock[lot]
            if origin == destination:
                continue
            pairs.add((ticket, lot))
            for cover, daily in prices:
                bill = sum((transport, transport, booking_fee, cleaning[lot], cover))
                for _ in range(days):
                    bill += rent
                    bill += daily
                for _ in range(cases):
                    local_total += local
                    remote_total += bill
    if len(requests) >= 16:
        ticket_counts = Counter(ticket for ticket, lot in pairs)
        lot_counts = Counter(lot for ticket, lot in pairs)
        assert any(ticket_counts[ticket] > 1 and lot_counts[lot] > 1 for ticket, lot in pairs)
    assert pairs
    return local_total - remote_total


def main():
    tables = syntax()
    for seed in (0, 1, -1, 22, 3209, 2**70):
        for n in (1, 2, 3, 4, 5, 7, 10, 13, 16, 23):
            data = generate(seed, n)
            assert type(data) is dict and data.keys() == tables
            assert data == generate(seed, n)
            for records in data.values():
                assert type(records) is tuple and len(records) == n
                for row in records:
                    assert type(row) is tuple and len(row) == 4
                    assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
            result = direct(data)
            assert type(result) is int and result == invoice(data)

    # Only the three cases in lot 12 qualify. The two shipping offers
    # produce per-case savings of 390 and 325 cents.
    sample = {
        "bookings": ((9, 1, 2, 1000), (10, 2, 3, 700)),
        "couriers": ((9, 30, 100, 5), (9, 31, 130, 10)),
        "lots": ((11, 1, 2, 200), (12, 2, 3, 120)),
        "preparation": ((11, 10, 40, 50), (12, 4, 25, 15)),
        "policies": ((11, 21, 0, 0), (12, 22, 30, 10)),
    }
    assert direct(sample) == invoice(sample) == 2145
    sample["bookings"] = ((9, 1, 2, 100), (10, 2, 3, 700))
    assert direct(sample) == invoice(sample) == -3255

    large = generate(7, 8192)
    assert large.keys() == tables
    assert all(type(records) is tuple and len(records) == 8192 for records in large.values())


if __name__ == "__main__":
    main()
