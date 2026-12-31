"""Check the expression, generated data and an itemized receipt calculation."""

import ast
import builtins
import inspect
import keyword
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


TABLES = ("bookings", "bats", "ballpacks", "scoreboards")


def shape(node, rows):
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name) and node.value.id in rows
        assert isinstance(node.slice, ast.Constant)
        assert type(node.slice.value) is int and 0 <= node.slice.value < 4
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mult))
    a, b, c = shape(node.left, rows)
    x, y, z = shape(node.right, rows)
    return 1 + a + x, 1 + max(b, y), c * z if isinstance(node.op, ast.Mult) else c + z


def syntax():
    assert type(SOURCE) is str and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    query = ast.parse(SOURCE, mode="eval").body
    function = ast.parse(inspect.getsource(direct)).body[0]
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(query) == ast.dump(function.body[-1].value)
    assert isinstance(query, ast.Call) and isinstance(query.func, ast.Name)
    assert query.func.id == "sum" and len(query.args) == 1 and not query.keywords
    gen = query.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 4
    rows = set()
    for clause, table in zip(gen.generators, TABLES):
        assert not clause.ifs and not clause.is_async
        assert isinstance(clause.iter, ast.Name) and clause.iter.id == table
        assert isinstance(clause.target, ast.Name)
        rows.add(clause.target.id)
    assert len(rows | set(TABLES)) == 8
    for name in rows | set(TABLES):
        assert name.isascii() and name.isidentifier() and not name.startswith("_")
        assert not keyword.iskeyword(name) and not hasattr(builtins, name)
    assert {v.id for v in ast.walk(gen.elt) if isinstance(v, ast.Name)} == rows
    nodes, depth, terms = shape(gen.elt, rows)
    assert nodes <= 64 and depth <= 16 and terms <= 12


def schema(data, n):
    assert type(data) is dict and set(data) == set(TABLES)
    assert len(data["bookings"]) == n
    for name, limit in zip(TABLES, (n, 12, 6, 4)):
        table = data[name]
        assert type(table) is tuple and len(table) == min(n, limit)
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
            assert row[3] > 0
    for periods, players, tables, _ in data["bookings"]:
        assert 1 <= periods <= 6 and 1 <= tables <= 6
        assert 2 * tables <= players <= 4 * tables and players % 2 == 0
    for name in TABLES[1:]:
        assert len({row[0] for row in data[name]}) == len(data[name])
        assert all(fee >= 0 and deposit >= 0 for _, fee, deposit, _ in data[name])
    assert data["scoreboards"][0][1] == 0


def receipts(data):
    total = 0
    for visit, bat, pack, board in product(*(data[k] for k in TABLES)):
        periods, players, tables, visits = visit
        initial = [pack[1]] * tables
        recurring = [bat[1]] * players + [board[1]] * tables
        cents = sum(initial + recurring * periods)
        frequency = visits * bat[3] * pack[3] * board[3]
        total += frequency * cents ** 2
    return total


def check():
    syntax()
    for seed in (-77, 0, 1, 2, 23, 2**43 + 11):
        for n in (1, 2, 3, 4, 5, 6, 8, 12):
            data = generate(seed, n)
            schema(data, n)
            assert generate(seed, n) == data
            actual = direct(data)
            assert type(actual) is int and actual == receipts(data) > 0
    schema(generate(41, 8192), 8192)


if __name__ == "__main__":
    check()
    print("All checks passed")
