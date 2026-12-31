"""Validate the literal expression and count physical kit choices on tiny inputs."""

import ast
import builtins
from collections import Counter
from inspect import getsource
from itertools import product
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


TABLES = ("orders", "rails", "stiles", "glazing", "backing")


def terms(node, variables, depth=1):
    assert depth <= 16
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return 1
    if isinstance(node, ast.Subscript):
        assert node.value.id in variables and type(node.slice.value) is int
        assert 0 <= node.slice.value <= 3
        return 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a = terms(node.left, variables, depth + 1)
    b = terms(node.right, variables, depth + 1)
    return a * b if isinstance(node.op, ast.Mult) else a + b


def syntax():
    assert type(SOURCE) is str and SOURCE.isascii() and SOURCE.isprintable()
    assert len(SOURCE) <= 800
    source = ast.parse(SOURCE).body
    assert len(source) == 1 and isinstance(source[0], ast.Expr)
    call = source[0].value
    body = ast.parse(getsource(direct)).body[0].body
    assert isinstance(body[-1], ast.Return)
    assert ast.dump(call) == ast.dump(body[-1].value)
    assert isinstance(call, ast.Call) and call.func.id == "sum"
    assert len(call.args) == 1 and not call.keywords
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp)
    assert tuple(g.iter.id for g in gen.generators) == TABLES
    variables = set()
    for i, clause in enumerate(gen.generators):
        name = clause.target.id
        assert name not in variables and name not in TABLES and not clause.is_async
        assert len(clause.ifs) == int(i != 0)
        if clause.ifs:
            pred = clause.ifs[0]
            assert isinstance(pred, ast.Compare) and len(pred.ops) == 1
            assert isinstance(pred.ops[0], (ast.GtE, ast.LtE, ast.Eq))
            fields = (pred.left, pred.comparators[0])
            assert all(isinstance(f, ast.Subscript) and 0 <= f.slice.value <= 3 for f in fields)
            rows = {f.value.id for f in fields}
            assert name in rows and len(rows & variables) == 1
        variables.add(name)
    for name in variables.union(TABLES):
        assert name.isascii() and name[0].isalpha() and name.isidentifier()
        assert not keyword.iskeyword(name) and name not in vars(builtins)
    assert sum(1 for _ in ast.walk(gen.elt)) <= 64
    assert terms(gen.elt, variables) == 7


def inputs(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and set(data) == set(TABLES)
    assert data == generate(seed, n)
    for rows in data.values():
        assert type(rows) is tuple and len(rows) == n
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    return data


def physical_choices(data):
    # Check dimensions directly, independent of all format codes.
    total = 0
    count = 0
    for ticket, rail, stile, pane, board in product(*(data[t] for t in TABLES)):
        width, height = pane[1:3]
        if board[1:3] != (width, height):
            continue
        if ticket[:2] != (2 * width + 60, 2 * height + 60):
            continue
        if rail[0] - 2 * width < 60 or stile[0] - 2 * height < 60:
            continue
        parts = sum(component[3] for component in (rail, stile, pane, board))
        labor = 25 * rail[2] + 25 * stile[2]
        total += ticket[3] - (labor + parts)
        count += 1
    assert count > 0
    return total


def check():
    syntax()
    for seed in range(-3, 9):
        for n in range(1, 6):
            data = inputs(seed, n)
            result = direct(data)
            assert type(result) is int and result == physical_choices(data)
        data = inputs(seed, 16)
        jobs = Counter(row[2] for row in data["orders"])
        panes = Counter(row[0] for row in data["glazing"])
        boards = Counter(row[0] for row in data["backing"])
        assert any(min(jobs[k], panes[k], boards[k]) >= 2 for k in jobs)
    assert generate(0, 4) != generate(1, 4)
    large = generate(127, 8192)
    assert set(large) == set(TABLES)
    for rows in large.values():
        assert type(rows) is tuple and len(rows) == 8192
        for index in (0, 4096, 8191):
            row = rows[index]
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)


if __name__ == "__main__":
    check()
