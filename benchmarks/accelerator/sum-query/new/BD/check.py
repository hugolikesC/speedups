"""Check query form, deterministic generation and individual office choices."""

import ast
import builtins
import inspect
import keyword
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import workload


def column(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value <= 3
    return node.value.id


def inspect_sum(node, names, depth=1):
    assert depth <= 16
    if isinstance(node, ast.Subscript):
        names.add(column(node))
        return 1, 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    left, a = inspect_sum(node.left, names, depth + 1)
    right, b = inspect_sum(node.right, names, depth + 1)
    return 1 + left + right, a * b if isinstance(node.op, ast.Mult) else a + b


def check_source():
    source = workload.SOURCE
    assert type(source) is str and 0 < len(source) <= 800 and source.splitlines() == [source]
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    query = statement.value
    tree = ast.parse(inspect.getsource(workload))
    literal, = (item.value for item in tree.body if isinstance(item, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "SOURCE" for t in item.targets))
    assert isinstance(literal, ast.Constant) and literal.value == source
    direct, = (f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    assert isinstance(direct.body[-1], ast.Return)
    assert ast.dump(query) == ast.dump(direct.body[-1].value)
    assert isinstance(query, ast.Call) and isinstance(query.func, ast.Name)
    assert query.func.id == "sum" and not query.keywords
    generator, = query.args
    assert isinstance(generator, ast.GeneratorExp) and len(generator.generators) == 3
    rows, tables = set(), set()
    for index, clause in enumerate(generator.generators):
        assert not clause.is_async
        assert isinstance(clause.iter, ast.Name) and isinstance(clause.target, ast.Name)
        row, table = clause.target.id, clause.iter.id
        assert row != table
        for identifier in (row, table):
            assert identifier.isascii() and identifier.isidentifier()
            assert not identifier.startswith("_") and not keyword.iskeyword(identifier)
            assert not hasattr(builtins, identifier) and identifier not in rows | tables
        if index:
            predicate, = clause.ifs
            assert isinstance(predicate, ast.Compare)
            op, = predicate.ops
            assert isinstance(op, ast.Lt if index == 1 else ast.GtE)
            right, = predicate.comparators
            pair = {column(predicate.left), column(right)}
            assert row in pair and len(pair & rows) == 1
        else:
            assert not clause.ifs
        rows.add(row)
        tables.add(table)
    assert tables == {"teams", "banks", "windows"}
    used = set()
    nodes, terms = inspect_sum(generator.elt, used)
    assert nodes <= 64 and terms == 9 and used == rows


def check_tables(data, n):
    assert type(data) is dict and set(data) == {"teams", "banks", "windows"}
    for name, table in data.items():
        assert type(name) is str and type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(value) is int and abs(value) <= 1_000_000 for value in row)
    teams, banks, windows = data["teams"], data["banks"], data["windows"]
    assert len(teams) == n
    assert all(workers > 0 and duration > 0 for _, workers, duration, _ in teams)
    assert all(width > 0 and copies > 0 for _, _, width, copies in banks)
    assert all(0 <= start < start + length <= 40 and rooms > 0
               for _, length, start, rooms in windows)
    # Verify overlap without comparing the Cartesian product at large sizes.
    narrowest = min(bank[2] for bank in banks)
    shortest = min(window[1] for window in windows)
    universal = sum(1 for _, size, duration, _ in teams if size < narrowest and duration <= shortest)
    assert universal
    if n >= 16:
        assert min(universal, len(banks), len(windows)) >= 2


def enumerate_options(data):
    # Try specific starting desks and clock times in each physical location.
    total = 0
    for _, people, length, _ in data["teams"]:
        desk_starts = 0
        for _, _, width, copies in data["banks"]:
            row = range(width)
            for _ in range(copies):
                for first in row:
                    occupied = row[first:first + people]
                    if len(occupied) == people and any(d not in occupied for d in row):
                        desk_starts += 1
        meetings = 0
        for _, duration, opens, rooms in data["windows"]:
            free = range(opens, opens + duration)
            for _ in range(rooms):
                for first in free:
                    if first + length - 1 in free:
                        meetings += 1
        total += desk_starts * meetings
    return total


def boundaries():
    # The four-person team cannot fill a whole four-desk row. Its meeting
    # can fill the entire four-quarter interval. Two requests have no option.
    data = {
        "teams": ((1, 4, 4, 0), (2, 5, 3, 1), (3, 6, 2, 0), (4, 2, 5, 1)),
        "banks": ((11, 1, 4, 2), (12, 1, 6, 1)),
        "windows": ((1, 4, 2, 2), (2, 3, 10, 1)),
    }
    assert enumerate_options(data) == workload.direct(data) == 6 + 10


if __name__ == "__main__":
    check_source()
    boundaries()
    for seed in (0, 1, -23, 45217, 2**44 + 33):
        for n in (1, 2, 4, 6, 7, 8, 9, 16, 17, 24):
            data = workload.generate(seed, n)
            check_tables(data, n)
            assert data == workload.generate(seed, n)
            result = workload.direct(data)
            assert type(result) is int and result == enumerate_options(data), (seed, n)
        check_tables(workload.generate(seed, 8192), 8192)
    print("Syntax, boundary example, 50 direct queries and five full-size inputs passed")
