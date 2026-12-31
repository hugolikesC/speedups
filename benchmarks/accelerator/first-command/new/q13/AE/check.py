"""Validate the static expression, generated records and physical choices."""

import ast
import builtins
import inspect
from itertools import product
from keyword import iskeyword
from math import prod
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from workload import SOURCE, direct, generate


def field(node, allowed):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert node.value.id in allowed
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value <= 3


def arithmetic(node, names):
    if isinstance(node, ast.Subscript):
        field(node, names)
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mult, ast.Sub))
    a, b, c = arithmetic(node.left, names)
    x, y, z = arithmetic(node.right, names)
    terms = c * z if isinstance(node.op, ast.Mult) else c + z
    return a + x + 1, max(b, y) + 1, terms


def check_source():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    call = ast.parse(SOURCE, mode="eval").body
    function = ast.parse(inspect.getsource(direct)).body[0]
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(call) == ast.dump(function.body[-1].value)
    assert isinstance(call, ast.Call) and call.func.id == "sum"
    assert len(call.args) == 1 and not call.keywords
    body = call.args[0]
    assert isinstance(body, ast.GeneratorExp) and len(body.generators) == 4
    names, tables = [], []
    for clause in body.generators:
        row, table = clause.target.id, clause.iter.id
        assert not clause.is_async and len(clause.ifs) == int(bool(names))
        if names:
            condition, = clause.ifs
            assert isinstance(condition, ast.Compare) and len(condition.ops) == 1
            assert isinstance(condition.ops[0], (ast.Eq, ast.GtE))
            field(condition.left, (row,))
            field(condition.comparators[0], names)
        names.append(row)
        tables.append(table)
    assert len(set(names + tables)) == 8
    for name in names + tables:
        assert name.isidentifier() and name[0].isalpha()
        assert not iskeyword(name) and not hasattr(builtins, name)
    assert tables == ["shelves", "liners", "rails", "kits"]
    nodes, depth, terms = arithmetic(body.elt, names)
    assert nodes <= 64 and depth <= 16 and terms <= 12


def schema(data, n):
    assert type(data) is dict and set(data) == {"shelves", "liners", "rails", "kits"}
    for name, table in data.items():
        assert type(name) is str and type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(value) is int and -1000000 <= value <= 1000000 for value in row)
            if name == "shelves":
                assert all(value > 0 for value in row) and row[1] <= 1200
            else:
                assert min(row[:3]) > 0 and 0 <= row[3] < row[2]


def physical_units(lot):
    # Walk the cartons, skipping the already issued units in order.
    _, cartons, size, skip = lot
    remaining = 0
    for _ in range(cartons):
        for _ in range(size):
            if skip:
                skip -= 1
            else:
                remaining += 1
    return remaining


def recount(data):
    # Check combinations in supply order, then visit each individual shelf.
    total = 0
    for kit, rail, liner, bay in product(data["kits"], data["rails"],
                                         data["liners"], data["shelves"]):
        depth, span, thickness, positions = bay
        if (thickness, depth) != (kit[0], liner[0]) or span > rail[0]:
            continue
        choices = prod(physical_units(lot) for lot in (kit, rail, liner))
        for _ in range(positions):
            total += choices
    return total


def hand_check():
    # Three long shelves each have 7 x 2 x 4 choices. Four short ones
    # each have 3 x 4 x 3. The 899 mm rail misses the longer span by one.
    data = {
        "shelves": ((250, 900, 18, 2), (250, 900, 18, 1), (300, 600, 25, 4)),
        "liners": ((250, 2, 3, 1), (250, 1, 2, 0), (300, 1, 4, 1)),
        "rails": ((900, 1, 3, 1), (899, 1, 2, 0), (599, 1, 4, 0)),
        "kits": ((18, 1, 3, 1), (18, 1, 3, 1), (25, 1, 4, 1)),
    }
    schema(data, 3)
    assert direct(data) == recount(data) == 312
    data["kits"] = ((16, 1, 3, 0),) * 3
    assert direct(data) == recount(data) == 0


def check():
    check_source()
    hand_check()
    for seed in (-37, 0, 1, 2, 17, 63, 105, 10**18):
        for n in range(1, 8):
            data = generate(seed, n)
            schema(data, n)
            assert data == generate(seed, n)
            result = direct(data)
            assert type(result) is int and result > 0 and result == recount(data)
    assert generate(5, 7) != generate(6, 7)
    for n in (16, 72, 351, 8192):
        data = generate(17, n)
        schema(data, n)
        if n == 16:
            depths = [row[0] for row in data["shelves"]]
            stock = [row[0] for row in data["liners"]]
            assert any(depths.count(d) >= 2 and stock.count(d) >= 2 for d in depths)
    print("All checks passed")


if __name__ == "__main__":
    check()
