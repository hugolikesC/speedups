"""Check the query and price individual kits from an article pick list."""

import ast
import builtins
from collections import Counter
from inspect import getsource
from keyword import iskeyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def column(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and node.slice.value in range(4)
    return node.value.id


def arithmetic(node, fields):
    if isinstance(node, ast.Subscript):
        fields.add(column(node))
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, b, c = arithmetic(node.left, fields)
    d, e, f = arithmetic(node.right, fields)
    return 1 + a + d, 1 + max(b, e), c * f if isinstance(node.op, ast.Mult) else c + f


def syntax():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    function, = ast.parse(getsource(direct)).body
    returned = function.body[-1]
    assert isinstance(returned, ast.Return) and ast.dump(returned.value) == ast.dump(call)
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords
    query, = call.args
    assert isinstance(query, ast.GeneratorExp) and len(query.generators) == 4
    rows, tables = set(), set()
    for clause, op in zip(query.generators, (None, ast.Eq, ast.LtE, ast.Eq)):
        assert not clause.is_async
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        assert row != table
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not iskeyword(name) and not hasattr(builtins, name)
            assert name not in rows and name not in tables
        if op is None:
            assert not clause.ifs
        else:
            condition, = clause.ifs
            assert isinstance(condition, ast.Compare)
            operator, = condition.ops
            other, = condition.comparators
            assert isinstance(operator, op)
            assert column(condition.left) == row and column(other) in rows
        rows.add(row)
        tables.add(table)
    fields = set()
    nodes, depth, terms = arithmetic(query.elt, fields)
    assert fields == rows and nodes <= 64 and depth <= 16 and terms <= 12
    return tables


def pick_list_cost(data):
    # Expand the seats and tables separately. Collect all matching units
    # before applying a price, even for articles used at several tiers.
    prices = {sku: cents - credit for sku, _, cents, credit in data["offers"]}
    assert len(prices) == len(data["offers"])
    levels = {}
    for tier, sku, shared, personal in data["requirements"]:
        levels.setdefault(tier, []).append((sku, shared, personal))
    rooms = {rid: (tables, seats, staff) for rid, tables, seats, staff in data["rooms"]}
    assert len(rooms) == len(data["rooms"])
    picked = Counter()
    for rid, tier, current, target in data["shelves"]:
        tables, seats, staff = rooms[rid]
        assert 0 <= current <= target and 1 <= tier <= 3
        kit = Counter()
        for level in range(1, tier + 1):
            for sku, shared, personal in levels.get(level, ()):
                for _ in range(tables):
                    kit[sku] += shared
                    for _ in range(seats):
                        kit[sku] += personal
                for _ in range(staff):
                    kit[sku] += personal
        for _ in range(current, target):
            picked.update(kit)
    return sum(prices[sku] * count for sku, count in picked.items())


def main():
    tables = syntax()
    for seed in (0, 1, 8, 42, 533, -328):
        for n in (1, 2, 3, 5, 8, 10, 11, 16, 23, 32):
            data = generate(seed, n)
            assert type(data) is dict and data.keys() == tables and data == generate(seed, n)
            assert len(data["shelves"]) == n
            for rows in data.values():
                assert type(rows) is tuple and 1 <= len(rows) <= n
                for row in rows:
                    assert type(row) is tuple and len(row) == 4
                    assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
            if n >= 16:
                assert sum(req[0] == 1 for req in data["requirements"]) >= 2
                assert sum(s[2] < s[3] for s in data["shelves"]) >= 2
            result = direct(data)
            assert type(result) is int and result == pick_list_cost(data) > 0

    example = {
        "shelves": ((7, 1, 1, 3), (7, 2, 2, 3), (8, 1, 0, 1), (7, 3, 2, 2)),
        "rooms": ((7, 2, 3, 1), (8, 1, 2, 1)),
        "requirements": ((1, 10, 1, 1), (2, 11, 2, 0), (3, 10, 0, 2)),
        "offers": ((10, 2, 15, 5), (11, 3, 20, 3)),
    }
    assert direct(example) == pick_list_cost(example) == 180 + 158 + 40
    large = generate(19, 8192)
    assert large.keys() == tables and len(large["shelves"]) == 8192
    assert all(1 <= len(rows) <= 8192 for rows in large.values())
    print("Passed syntax, schema, 60 pick lists, worked example and maximum generation")


if __name__ == "__main__":
    main()
