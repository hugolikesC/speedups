"""Check the static expression and reconstruct schedules from raw fields."""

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


def dimensions(node):
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name)
        assert isinstance(node.slice, ast.Constant)
        assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
        return 1, 1, 1, {node.value.id}
    assert isinstance(node, ast.BinOp)
    assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, x, s, left = dimensions(node.left)
    b, y, t, right = dimensions(node.right)
    terms = s * t if isinstance(node.op, ast.Mult) else s + t
    return a + b + 1, max(x, y) + 1, terms, left | right


def check_source():
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    assign, = [s for s in module.body if isinstance(s, ast.Assign)
               and isinstance(s.targets[0], ast.Name) and s.targets[0].id == "SOURCE"]
    assert isinstance(assign.value, ast.Constant) and assign.value.value == SOURCE
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    query = statement.value
    function, = [s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct"]
    result = function.body[-1]
    assert isinstance(result, ast.Return) and ast.dump(query) == ast.dump(result.value)

    assert isinstance(query, ast.Call) and isinstance(query.func, ast.Name)
    assert query.func.id == "sum" and not query.keywords
    gen, = query.args
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 4
    names, rows, tables = set(), set(), set()
    for clause in gen.generators:
        assert not clause.ifs and not clause.is_async
        for node in (clause.target, clause.iter):
            assert isinstance(node, ast.Name)
            word = node.id
            assert word.isascii() and word.isidentifier() and not word.startswith("_")
            assert not keyword.iskeyword(word) and not hasattr(builtins, word)
            assert word not in names
            names.add(word)
        rows.add(clause.target.id)
        tables.add(clause.iter.id)
    size, depth, terms, factors = dimensions(gen.elt)
    assert size <= 64 and depth <= 16 and terms == 9 and factors == rows
    assert tables == {"departures", "layouts", "trials", "turnovers"}


def validate(data, n):
    assert type(data) is dict
    lengths = {"departures": n, "layouts": (n + 3) // 4,
               "trials": (n + 7) // 8, "turnovers": (n + 1) // 2}
    assert data.keys() == lengths.keys()
    for name, table in data.items():
        assert type(name) is str and type(table) is tuple
        assert 1 <= len(table) == lengths[name] <= n
        if n >= 16:
            assert len(table) >= 2
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    for room, scheduled, left, delay in data["departures"]:
        assert 1 <= room <= 12 and left - scheduled == delay
    for rows, remaining, per_row, stowed in data["layouts"]:
        assert rows > 0 and per_row > 0 and min(remaining, stowed) >= 0
        assert remaining + stowed == rows * per_row
    for pace, workers, stations, elapsed in data["trials"]:
        assert min(pace, workers, stations) > 0 and elapsed == stations * pace
    for end, start, gap, people in data["turnovers"]:
        assert start - end == gap >= 0 and 1 <= people <= 24


def replay(data):
    """Ignore all four derived inputs used by the query and replay each handover."""
    assert prod(map(len, data.values())) <= 4096
    score = 0
    for exit_log, plan, reset, booking in product(
            data["departures"], data["layouts"], data["trials"], data["turnovers"]):
        _, end, vacated, _ = exit_log
        rows, _, seats, packed = plan
        _, _, stations, elapsed = reset
        previous_end, next_start, _, people = booking
        ready = previous_end + (vacated - end)
        for _ in range(rows * seats - packed):
            ready += elapsed // stations
        penalty = abs(ready - next_start) ** 2
        for _ in range(people):
            score += penalty
    return score


def example():
    # Leaving one minute early and clearing twelve stations at half a minute
    # each puts readiness five minutes after the scheduled end.
    data = {
        "departures": ((2, 36000, 35940, -60),),
        "layouts": ((4, 12, 4, 4),),
        "trials": ((30, 1, 6, 180),),
        "turnovers": ((43200, 43500, 300, 12),),
    }
    assert direct(data) == replay(data) == 0
    data["turnovers"] += ((39600, 39600, 0, 2), (54000, 54600, 600, 5))
    assert direct(data) == replay(data) == 630_000
    data["layouts"] *= 2
    assert direct(data) == replay(data) == 1_260_000


if __name__ == "__main__":
    check_source()
    example()
    for seed in (-1, 0, 1, 2, 77, 31415):
        for n in (1, 2, 4, 5, 8, 9, 12, 16, 17, 20):
            data = generate(seed, n)
            validate(data, n)
            assert data == generate(seed, n)
            result = direct(data)
            assert type(result) is int and result == replay(data), (seed, n)
    data = generate(39, 8192)
    validate(data, 8192)
    assert data == generate(39, 8192)
    print("All checks passed.")
