"""Validate the static query and independently price tiny laundry jobs."""

import ast
import builtins
from fractions import Fraction
import inspect
from itertools import product
import keyword
from math import prod
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def arithmetic(node, used):
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name) and isinstance(node.slice, ast.Constant)
        assert type(node.slice.value) is int and 0 <= node.slice.value < 4
        used.add(node.value.id)
        return 1, 1, 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, h, s = arithmetic(node.left, used)
    b, k, t = arithmetic(node.right, used)
    return 1 + a + b, 1 + max(h, k), s * t if isinstance(node.op, ast.Mult) else s + t


def syntax():
    text = workload.SOURCE
    assert type(text) is str and text == text.strip() and len(text) <= 800
    assert len(text.splitlines()) == 1
    statement, = ast.parse(text).body
    assert isinstance(statement, ast.Expr)
    query = statement.value
    direct = ast.parse(inspect.getsource(workload.direct)).body[0]
    assert isinstance(direct.body[-1], ast.Return)
    assert ast.dump(query) == ast.dump(direct.body[-1].value)
    assert isinstance(query, ast.Call) and isinstance(query.func, ast.Name)
    assert query.func.id == "sum" and len(query.args) == 1 and not query.keywords
    gen = query.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 4
    identifiers, names = set(), set()
    for clause in gen.generators:
        assert not clause.is_async and not clause.ifs
        for node in (clause.target, clause.iter):
            assert isinstance(node, ast.Name)
            name = node.id
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and name not in vars(builtins)
            assert name not in identifiers
            identifiers.add(name)
        names.add(clause.iter.id)
    used = set()
    nodes, depth, terms = arithmetic(gen.elt, used)
    assert used == identifiers - names
    assert nodes <= 64 and depth <= 16 and terms <= 12
    return names


def generate(seed, n, names):
    data = workload.generate(seed, n)
    assert type(data) is dict and set(data) == names and data == workload.generate(seed, n)
    assert len(data["orders"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        assert len(table) >= 2 or n < 16
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    return data


def check_totals(data):
    assert prod(map(len, data.values())) <= 1000
    cents = Fraction()
    for sale, program, machine, fees in product(
        data["orders"], data["washers"], data["dryers"], data["tariffs"]
    ):
        towels, sheets, revenue, loads = sale
        wash_wh, litres, wet_towels, wet_sheets = program
        start_wh, evaporation, tumble, upkeep = machine
        power, water, detergent, labour = fees
        water_kg = Fraction(towels * wet_towels + sheets * wet_sheets, 1000)
        drying_wh = start_wh + evaporation * water_kg + tumble * (towels + sheets)
        kwh = (wash_wh + drying_wh) / 1000
        utility = kwh * power + Fraction(litres, 1000) * water
        expenses = utility + detergent * (towels + sheets) + labour + upkeep
        cents += loads * (revenue - expenses)
    actual = workload.direct(data)
    assert type(actual) is int and actual == cents * 1_000_000
    return actual


if __name__ == "__main__":
    tables = syntax()
    for seed in range(9):
        for size in (1, 2, 5, 8, 10, 16):
            check_totals(generate(seed, size, tables))
    sample = {
        "orders": ((4, 6, 1250, 2),),
        "washers": ((1100, 100, 500, 250),),
        "dryers": ((200, 1000, 20, 30),),
        "tariffs": ((20, 300, 8, 200),),
    }
    assert check_totals(sample) == 1_620_000_000
    sample["orders"] = ((4, 6, 680, 2), (4, 6, 200, 2))
    assert check_totals(sample) == 0
    generate(11, 8192, tables)
