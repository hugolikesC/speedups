"""Validate the static comprehension and compare it with itemized invoices."""

import ast
import builtins
import keyword
import sys
from itertools import product
from math import prod
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def arithmetic(node, rows):
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name) and node.value.id in rows
        assert isinstance(node.slice, ast.Constant)
        assert type(node.slice.value) is int and 0 <= node.slice.value < 4
        return 1, 1, 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, da, ta = arithmetic(node.left, rows)
    b, db, tb = arithmetic(node.right, rows)
    terms = ta * tb if isinstance(node.op, ast.Mult) else ta + tb
    return 1 + a + b, 1 + max(da, db), terms


def syntax():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    literal, = (s.value for s in module.body if isinstance(s, ast.Assign)
                and isinstance(s.targets[0], ast.Name) and s.targets[0].id == "SOURCE")
    assert isinstance(literal, ast.Constant) and literal.value == SOURCE
    definition, = (s for s in module.body if isinstance(s, ast.FunctionDef)
                   and s.name == "direct")
    returned, = (s for s in definition.body if isinstance(s, ast.Return))
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    query = statement.value
    assert ast.dump(query) == ast.dump(returned.value)
    assert isinstance(query, ast.Call) and not query.keywords
    assert isinstance(query.func, ast.Name) and query.func.id == "sum"
    generator, = query.args
    assert isinstance(generator, ast.GeneratorExp) and len(generator.generators) == 4
    names, rows, tables = set(), set(), set()
    for clause in generator.generators:
        assert not clause.ifs and not clause.is_async
        for name, group in ((clause.target, rows), (clause.iter, tables)):
            assert isinstance(name, ast.Name)
            ident = name.id
            assert ident.isascii() and ident.isidentifier() and not ident.startswith("_")
            assert not keyword.iskeyword(ident) and not hasattr(builtins, ident)
            assert ident not in names
            names.add(ident)
            group.add(ident)
    nodes, depth, terms = arithmetic(generator.elt, rows)
    assert nodes <= 64 and depth <= 16 and terms <= 12
    assert {v.id for v in ast.walk(generator.elt) if isinstance(v, ast.Name)} == rows
    return tables


def invoices(data):
    """Bill each day in sequence, including the morning of the first day."""
    assert prod(map(len, data.values())) <= 4096
    total = 0
    for trip, bike, rack, van in product(data["trips"], data["bikes"],
                                        data["racks"], data["vans"]):
        riders, days, fitted, km = trip
        _, first, later, booking = bike
        _, install, accessory, remove = rack
        _, callout, road, loading = van
        total += booking + fitted * install
        for day in range(days):
            total += riders * (first if day == 0 else later)
            total += fitted * accessory
        total += fitted * remove
        total += callout + road * km + loading * riders
    return total


def checked_data(seed, n, names):
    data = generate(seed, n)
    assert type(data) is dict and set(data) == names
    assert data == generate(seed, n)
    assert len(data["trips"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        if n >= 16:
            assert len(table) > 1
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and 0 <= v <= 1_000_000 for v in row)
    assert all(0 <= fitted <= riders and days >= 1 and km > 0
               for riders, days, fitted, km in data["trips"])
    assert all(0 < later < first for _, first, later, _ in data["bikes"])
    return data


def main():
    names = syntax()
    for seed in range(10):
        for n in (1, 2, 5, 9, 16, 35):
            data = checked_data(seed, n, names)
            actual = direct(data)
            assert type(actual) is int and actual == invoices(data)

    example = {"trips": ((2, 1, 0, 10),), "bikes": ((2, 2000, 1500, 100),),
               "racks": ((1, 300, 500, 100), (2, 500, 700, 300)),
               "vans": ((3, 1500, 100, 200),)}
    assert direct(example) == 2 * 7000
    example["trips"] = ((2, 3, 1, 10),)
    example["racks"] = example["racks"][:1]
    assert direct(example) == 14900
    checked_data(19, 8192, names)
    print("Passed syntax, 60 tiny invoices, two hand checks and large generation.")


if __name__ == "__main__":
    main()
