"""Validate the static expression and check it by elapsed journey time."""

import ast
import builtins
import keyword
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def column(node, allowed):
    assert isinstance(node, ast.Subscript)
    assert isinstance(node.value, ast.Name) and node.value.id in allowed
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value < 4
    return node.value.id


def dimensions(node, rows):
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1
    if isinstance(node, ast.Subscript):
        column(node, rows)
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    x, dx, tx = dimensions(node.left, rows)
    y, dy, ty = dimensions(node.right, rows)
    return 1 + x + y, 1 + max(dx, dy), tx * ty if isinstance(node.op, ast.Mult) else tx + ty


def syntax():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    literal, = (s.value for s in tree.body if isinstance(s, ast.Assign)
                and isinstance(s.targets[0], ast.Name) and s.targets[0].id == "SOURCE")
    assert isinstance(literal, ast.Constant) and literal.value == SOURCE
    function, = (s for s in tree.body if isinstance(s, ast.FunctionDef) and s.name == "direct")
    returned, = (s.value for s in function.body if isinstance(s, ast.Return))
    stmt, = ast.parse(SOURCE).body
    assert isinstance(stmt, ast.Expr) and ast.dump(stmt.value) == ast.dump(returned)
    assert isinstance(returned, ast.Call) and not returned.keywords
    assert isinstance(returned.func, ast.Name) and returned.func.id == "sum"
    query, = returned.args
    assert isinstance(query, ast.GeneratorExp) and len(query.generators) == 4

    names, tables, rows = set(), set(), set()
    for clause in query.generators:
        assert not clause.is_async
        for token in (clause.target, clause.iter):
            assert isinstance(token, ast.Name)
            text = token.id
            assert text.isascii() and text.isidentifier() and not text.startswith("_")
            assert text not in names and not keyword.iskeyword(text) and not hasattr(builtins, text)
            names.add(text)
        tables.add(clause.iter.id)
        new = clause.target.id
        if rows:
            test, = clause.ifs
            assert isinstance(test, ast.Compare) and len(test.ops) == 1
            assert isinstance(test.ops[0], ast.Eq)
            second, = test.comparators
            pair = {column(test.left, rows | {new}), column(second, rows | {new})}
            assert new in pair and len(pair) == 2
        else:
            assert not clause.ifs
        rows.add(new)
    nodes, depth, terms = dimensions(query.elt, rows)
    assert nodes <= 64 and depth <= 16 and terms <= 12
    assert {s.id for s in ast.walk(query.elt) if isinstance(s, ast.Name)} == rows
    return tables


def structure(seed, n, tables):
    data = generate(seed, n)
    assert type(data) is dict and set(data) == tables
    assert generate(seed, n) == data and len(data["coaches"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    inbound = Counter(row[2] for row in data["crossings"])
    outbound = Counter(row[1] for row in data["launches"])
    assert inbound.keys() == outbound.keys()
    if n >= 16:
        assert all(inbound[w] >= 2 and outbound[w] >= 2 for w in inbound)
    assert {r[1] for r in data["coaches"]} == {r[0] for r in data["crossings"]}
    assert {r[1] for r in data["shuttles"]} == {r[3] for r in data["launches"]}
    return data


def elapsed(data):
    first = {row[0]: row for row in data["crossings"]}
    last = {row[3]: row for row in data["launches"]}
    assert len(first) == len(data["crossings"]) and len(last) == len(data["launches"])
    minutes = routes = 0
    for _, start, arrival, approach in data["coaches"]:
        _, depart, wave, dock = first[start]
        for _, finish, leave, exit_walk in data["shuttles"]:
            sail, onward, land, _ = last[finish]
            if wave != onward:
                continue
            assert arrival + approach <= depart and dock + 10 <= sail and land + exit_walk <= leave
            sailing = (dock - depart) + (land - sail)
            minutes += (leave - arrival) - sailing - (approach + 10 + exit_walk)
            routes += 1
    assert routes > 0
    return minutes


def main():
    tables = syntax()
    for seed in range(8):
        for n in (1, 3, 7, 12, 16, 25, 49):
            data = structure(seed, n, tables)
            answer = direct(data)
            assert type(answer) is int and answer == elapsed(data)
    structure(49, 8192, tables)
    print("Passed syntax, 56 itinerary comparisons and maximum-size generation.")


if __name__ == "__main__":
    main()
