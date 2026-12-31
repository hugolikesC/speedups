"""Verify the query syntax and compare costs with a packing calculation."""

import ast
import builtins
import inspect
import keyword
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def syntax():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    query = ast.parse(SOURCE, mode="eval").body
    function = ast.parse(inspect.getsource(direct)).body[0]
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(query) == ast.dump(function.body[-1].value)
    assert isinstance(query, ast.Call) and isinstance(query.func, ast.Name)
    assert query.func.id == "sum" and len(query.args) == 1 and not query.keywords
    generator = query.args[0]
    assert isinstance(generator, ast.GeneratorExp) and len(generator.generators) == 3
    names = set()
    for clause in generator.generators:
        assert not clause.is_async
        for node in (clause.target, clause.iter):
            assert isinstance(node, ast.Name)
            name = node.id
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            assert name not in names
            names.add(name)
    first, second, third = generator.generators
    assert not first.ifs and len(second.ifs) == len(third.ifs) == 1
    assert isinstance(second.ifs[0], ast.Compare) and isinstance(third.ifs[0], ast.Compare)
    assert [type(op) for op in second.ifs[0].ops] == [ast.LtE]
    assert [type(op) for op in third.ifs[0].ops] == [ast.Eq]


def schema(data, n):
    assert type(data) is dict and set(data) == {"bookings", "rules", "contents"}
    assert len(data["bookings"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    ceiling = 6 * max(1, min(6, (2 * n) // 5))
    for number, (ticket, places, sessions, studio) in enumerate(data["bookings"], 1):
        assert ticket == number and 1 <= places <= ceiling
        assert 1 <= sessions <= 4 and 1 <= studio <= 8
    kinds = set(range(1, min(n, 3) + 1))
    assert len(data["contents"]) == min(n, 12)
    assert {row[0] for row in data["contents"]} == kinds
    assert len({row[1] for row in data["contents"]}) == len(data["contents"])
    assert all(units > 0 and price > 0 for _, _, units, price in data["contents"])
    expected_rules = []
    for kind in kinds:
        size = 12 if kind == 3 else 6
        copies = 2 if kind == 2 else 1
        expected_rules.extend((start, kind, copies, size) for start in range(1, ceiling + 1, size))
    assert sorted(expected_rules) == sorted(data["rules"])


def packing_cost(data):
    # Independently count physical packs needed, without consulting any rule.
    packs = [0, 0, 0, 0]
    for _, places, sessions, _ in data["bookings"]:
        tables = (places + 5) // 6
        packs[1] += sessions * tables
        packs[2] += sessions * tables * 2
        packs[3] += sessions * ((places + 11) // 12)
    cost = 0
    for kind, _, units, price in data["contents"]:
        cost += packs[kind] * units * price
    return cost


def check():
    syntax()
    seen = set()
    for seed in (-1, 0, 1, 17, 490, 2**44 + 209):
        for n in (1, 2, 3, 4, 5, 8, 10, 13, 15, 16, 29, 46):
            data = generate(seed, n)
            assert data == generate(seed, n)
            schema(data, n)
            total = direct(data)
            assert type(total) is int and total == packing_cost(data) > 0
            if n >= 16:
                seen.update(row[1] for row in data["bookings"])
                assert sum(rule[1] == 1 for rule in data["rules"]) == 6
                assert sum(item[0] == 1 for item in data["contents"]) == 4
    assert {1, 6, 7, 12, 13, 24, 25, 36} <= seen
    schema(generate(9876, 8192), 8192)


if __name__ == "__main__":
    check()
    print("All 72 small comparisons and the large schema check passed")
