"""Verify the literal query and audit small rehearsal budgets independently."""

import ast
import builtins
import inspect
import keyword
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value < 4
    return node.value.id


def arithmetic(node, rows):
    if isinstance(node, ast.Subscript):
        assert field(node) in rows
        return 1, 1, 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1000000
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    n, d, t = arithmetic(node.left, rows)
    m, e, u = arithmetic(node.right, rows)
    return n + m + 1, max(d, e) + 1, t * u if isinstance(node.op, ast.Mult) else t + u


def syntax():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    tree = ast.parse(SOURCE)
    assert len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr)
    query = tree.body[0].value
    function = ast.parse(inspect.getsource(direct)).body[0]
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(function.body[-1].value) == ast.dump(query)
    assert isinstance(query, ast.Call) and isinstance(query.func, ast.Name)
    assert query.func.id == "sum" and len(query.args) == 1 and not query.keywords
    gen = query.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 3
    names, rows, operators = set(), set(), []
    for clause in gen.generators:
        assert isinstance(clause.iter, ast.Name) and isinstance(clause.target, ast.Name)
        assert not clause.is_async
        for name in (clause.iter.id, clause.target.id):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert name not in names and not keyword.iskeyword(name) and not hasattr(builtins, name)
            names.add(name)
        assert len(clause.ifs) == (1 if rows else 0)
        if clause.ifs:
            test = clause.ifs[0]
            assert isinstance(test, ast.Compare) and len(test.ops) == len(test.comparators) == 1
            sides = {field(test.left), field(test.comparators[0])}
            assert clause.target.id in sides and len(sides & rows) == 1
            operators.append(type(test.ops[0]))
        rows.add(clause.target.id)
    assert operators == [ast.LtE, ast.GtE]
    nodes, depth, terms = arithmetic(gen.elt, rows)
    assert nodes <= 64 and depth <= 16 and terms <= 12
    assert {node.id for node in ast.walk(gen.elt) if isinstance(node, ast.Name)} == rows
    assert names - rows == {"scenes", "sessions", "coaches"}


def checked(seed, n):
    data = generate(seed, n)
    if n <= 16:
        assert data == generate(seed, n)
    assert type(data) is dict and set(data) == {"scenes", "sessions", "coaches"}
    assert len(data["scenes"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    return data


def audit(data):
    assert len(data["scenes"]) <= 16
    allocated = spent = options = 0
    for coach, room, scene in product(data["coaches"], data["sessions"], data["scenes"]):
        cast, minutes, stipend, budget = scene
        _, rental, booked, equipment = room
        call, capacity, prep, wage = coach
        if minutes > booked or cast > capacity:
            continue
        options += 1
        allocated += budget
        spent += rental * booked + equipment
        spent += call + prep * wage + minutes * wage
        spent += sum(stipend for _ in range(cast))
    answer = direct(data)
    assert type(answer) is int and answer == allocated - spent
    return options


def main():
    syntax()
    for seed in range(10):
        for n in (1, 2, 4, 7, 11, 16):
            count = audit(checked(seed, n))
            assert count > 0
            if n == 16:
                assert count >= 4 * 8 * 6
    boundary = {
        "scenes": ((7, 60, 1000, 20000),),
        "sessions": ((1, 75, 60, 500), (2, 5, 59, 0)),
        "coaches": ((500, 7, 10, 100), (5, 6, 10, 5)),
    }
    assert audit(boundary) == 1 and direct(boundary) == 500
    boundary["coaches"] *= 2
    assert audit(boundary) == 2 and direct(boundary) == 1000
    boundary["scenes"] += ((7, 60, 1000, 19000),)
    assert audit(boundary) == 4 and direct(boundary) == 0
    boundary["scenes"] = ((8, 60, 1000, 20000),)
    assert audit(boundary) == 0 and direct(boundary) == 0
    assert generate(0, 16) != generate(1, 16)
    checked(31, 8192)
    print("Syntax, 60 small budgets, boundary cases and large generation passed.")


if __name__ == "__main__":
    main()
