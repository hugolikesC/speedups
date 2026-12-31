"""Verify the query structure and independently invoice each physical carton."""

import ast
import builtins
from collections import Counter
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


def shape(node, names):
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1
    if isinstance(node, ast.Subscript):
        names.add(field(node))
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    na, da, ta = shape(node.left, names)
    nb, db, tb = shape(node.right, names)
    terms = ta * tb if isinstance(node.op, ast.Mult) else ta + tb
    return 1 + na + nb, 1 + max(da, db), terms


def syntax():
    assert type(SOURCE) is str and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    returned = ast.parse(getsource(direct)).body[0].body[-1]
    assert isinstance(returned, ast.Return) and ast.dump(call) == ast.dump(returned.value)
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 4
    rows, tables = set(), set()
    for clause in gen.generators:
        assert not clause.is_async
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not iskeyword(name) and not hasattr(builtins, name)
            assert name not in rows and name not in tables
        assert row != table
        if rows:
            condition, = clause.ifs
            assert isinstance(condition, ast.Compare)
            op, = condition.ops
            right, = condition.comparators
            assert isinstance(op, ast.Eq)
            participants = {field(condition.left), field(right)}
            assert row in participants and len(participants & rows) == 1
        else:
            assert not clause.ifs
        rows.add(row)
        tables.add(table)
    names = set()
    nodes, depth, terms = shape(gen.elt, names)
    assert names == rows and nodes <= 64 and depth <= 16 and terms <= 12
    return tables


def invoice(data):
    addresses = {order: (zone, floors, lift) for order, zone, floors, lift in data["deliveries"]}
    prices = {zone: (base, kilo, stair) for zone, base, kilo, stair in data["tariffs"]}
    contents = {}
    for sku, copies, kg, packing in data["cartons"]:
        contents.setdefault(sku, []).extend(((kg, packing),) * copies)
    total = 0
    for order, sku, units, wrapping in data["order_lines"]:
        zone, floors, lift = addresses[order]
        base, kilo, stair = prices[zone]
        for _ in range(units):
            for kg, packing in contents[sku]:
                total += base + kg * kilo + packing + wrapping
                if not lift:
                    total += stair * floors
    return total


def main():
    tables = syntax()
    for seed in (0, 1, 2, 17, 29, 103):
        for n in (1, 2, 3, 4, 5, 8, 13, 16, 21, 32):
            data = generate(seed, n)
            assert type(data) is dict and data.keys() == tables and data == generate(seed, n)
            assert len(data["order_lines"]) == n
            for rows in data.values():
                assert type(rows) is tuple and 1 <= len(rows) <= n
                for row in rows:
                    assert type(row) is tuple and len(row) == 4
                    assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
            assert len({d[0] for d in data["deliveries"]}) == len(data["deliveries"])
            assert len({r[0] for r in data["tariffs"]}) == len(data["tariffs"])
            if n >= 16:
                ordered = Counter(line[1] for line in data["order_lines"])
                types = Counter(box[0] for box in data["cartons"])
                assert any(ordered[k] > 1 and types[k] > 1 for k in ordered)
            cost = direct(data)
            assert type(cost) is int and cost == invoice(data) > 0

    demo = {
        "deliveries": ((2, 1, 2, 0), (4, 1, 3, 1)),
        "tariffs": ((1, 400, 20, 80),),
        "order_lines": ((2, 9, 2, 30), (4, 9, 1, 0)),
        "cartons": ((9, 1, 20, 100), (9, 2, 5, 60)),
    }
    assert direct(demo) == invoice(demo) == 7200
    large = generate(7, 8192)
    assert large.keys() == tables and len(large["order_lines"]) == 8192
    assert all(1 <= len(rows) <= 8192 for rows in large.values())
    print("Syntax, 60 generated invoices, hand example and maximum generation passed")


if __name__ == "__main__":
    main()
