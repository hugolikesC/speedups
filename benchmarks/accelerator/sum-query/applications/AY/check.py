"""Validate the literal comprehension and tally individual visits and parcels."""

import ast
import builtins
import inspect
import keyword
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import SOURCE, direct, generate


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value < 4
    return node.value.id


def arithmetic(node, used):
    if isinstance(node, ast.Subscript):
        used.add(field(node))
        return 1, 1, 1
    assert isinstance(node, ast.BinOp)
    assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    na, da, ta = arithmetic(node.left, used)
    nb, db, tb = arithmetic(node.right, used)
    terms = ta * tb if isinstance(node.op, ast.Mult) else ta + tb
    return na + nb + 1, max(da, db) + 1, terms


def check_source():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    parsed = ast.parse(SOURCE)
    assert len(parsed.body) == 1 and isinstance(parsed.body[0], ast.Expr)
    call = parsed.body[0].value
    function = ast.parse(inspect.getsource(direct)).body[0]
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(call) == ast.dump(function.body[-1].value)
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and len(call.args) == 1 and not call.keywords
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 4
    tables, names = set(), set()
    for clause in gen.generators:
        assert not clause.is_async
        assert isinstance(clause.iter, ast.Name) and isinstance(clause.target, ast.Name)
        table, name = clause.iter.id, clause.target.id
        for word in (table, name):
            assert word.isascii() and word.isidentifier() and not word.startswith("_")
            assert not keyword.iskeyword(word) and word not in vars(builtins)
        assert len(clause.ifs) == (1 if names else 0)
        for test in clause.ifs:
            assert isinstance(test, ast.Compare) and len(test.ops) == 1
            assert isinstance(test.ops[0], ast.Eq)
            assert field(test.left) == name and field(test.comparators[0]) in names
        tables.add(table)
        names.add(name)
    assert len(tables | names) == 8
    used = set()
    nodes, depth, terms = arithmetic(gen.elt, used)
    assert used == names and nodes <= 64 and depth <= 16 and terms <= 12
    return tables


def tally(data):
    couriers = {row[0]: row[1:] for row in data["couriers"]}
    controllers = {row[0]: row[1:] for row in data["controllers"]}
    stops = {}
    for route, model, deliveries, returns in data["lockers"]:
        stops.setdefault(route, []).append((model, deliveries, returns))
    seconds = 0
    for route, assigned, runs, audit in data["duties"]:
        drop, collect, setup = couriers[assigned]
        for _ in range(runs):
            for model, deliveries, returns in stops[route]:
                login, opened, retrieved = controllers[model]
                seconds += audit + login + setup
                for _ in range(deliveries):
                    seconds += drop + opened
                for _ in range(returns):
                    seconds += collect + retrieved
    return seconds


def check(seed, n, tables):
    data = generate(seed, n)
    assert type(data) is dict and data.keys() == tables
    assert len(data["lockers"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    for name in ("couriers", "controllers"):
        assert len({row[0] for row in data[name]}) == len(data[name])
    if n <= 32:
        assert data == generate(seed, n)
        if n >= 16:
            visits = Counter(d[0] for d in data["duties"])
            banks = Counter(b[0] for b in data["lockers"])
            assert any(visits[r] > 1 and banks[r] > 1 for r in visits)
        value = direct(data)
        assert type(value) is int and value == tally(data) > 0


if __name__ == "__main__":
    tables = check_source()
    for seed in range(8):
        for n in (1, 2, 5, 8, 13, 16, 25, 32):
            check(seed, n, tables)
    repeated = {"duties": ((8, 9, 2, 4),) * 2, "lockers": ((8, 2, 3, 1),) * 2,
                "couriers": ((9, 6, 8, 10),), "controllers": ((2, 5, 3, 4),)}
    assert direct(repeated) == tally(repeated) == 464
    check(11, 8192, tables)
