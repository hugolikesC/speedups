"""Validate the query grammar and handwritten results without executing strings."""

import ast
import builtins
import keyword
import os
import re
import sys
from math import prod
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stress


def field(node, available):
    assert type(node) is ast.Subscript and type(node.value) is ast.Name
    assert node.value.id in available
    assert type(node.slice) is ast.Constant and type(node.slice.value) is int
    assert 0 <= node.slice.value < 4
    return node.value.id


def arithmetic(node, rows):
    if type(node) is ast.Subscript:
        field(node, rows)
        return 1, 1, 1
    if type(node) is ast.UnaryOp:
        assert type(node.op) is ast.USub and type(node.operand) is ast.Constant
        node = node.operand
    if type(node) is ast.Constant:
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1
    assert type(node) is ast.BinOp and type(node.op) in (ast.Add, ast.Sub, ast.Mult)
    n, d, t = arithmetic(node.left, rows)
    m, e, u = arithmetic(node.right, rows)
    return n + m + 1, 1 + max(d, e), t * u if type(node.op) is ast.Mult else t + u


def syntax(source, data, handwritten):
    assert type(source) is str and len(source) <= 800 and source.splitlines() == [source]
    parsed = ast.parse(source).body
    assert len(parsed) == 1 and type(parsed[0]) is ast.Expr
    call = parsed[0].value
    assert ast.dump(call) == ast.dump(handwritten)
    assert type(call) is ast.Call and type(call.func) is ast.Name and call.func.id == "sum"
    assert len(call.args) == 1 and not call.keywords
    gen = call.args[0]
    assert type(gen) is ast.GeneratorExp and 1 <= len(gen.generators) <= 8
    names, rows, tables = set(), set(), set()
    for clause in gen.generators:
        assert not clause.is_async and type(clause.target) is type(clause.iter) is ast.Name
        row, table = clause.target.id, clause.iter.id
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert name not in names and not keyword.iskeyword(name) and not hasattr(builtins, name)
            names.add(name)
        assert len(clause.ifs) <= int(bool(rows))
        for cond in clause.ifs:
            assert type(cond) is ast.Compare and len(cond.ops) == len(cond.comparators) == 1
            assert type(cond.ops[0]) in (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE)
            visible = rows | {row}
            x = field(cond.left, visible)
            y = field(cond.comparators[0], visible)
            assert (x == row) != (y == row)
        rows.add(row)
        tables.add(table)
    assert tables == data.keys()
    size, depth, terms = arithmetic(gen.elt, rows)
    assert size <= 64 and depth <= 16 and 1 <= terms <= 64


def assignments():
    module = ast.parse(Path(stress.__file__).read_text(encoding="utf-8"))
    function = next(f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "cases")
    literals, direct = [], []
    for stmt in function.body:
        if isinstance(stmt, ast.Assign) and isinstance(stmt.targets[0], ast.Name):
            name = stmt.targets[0].id
            if name == "source":
                assert type(stmt.value) is ast.Constant
                literals.append(stmt.value.value)
            if name == "expected":
                direct.append(stmt.value)
    assert len(literals) == len(direct) == 8
    return tuple(zip(literals, direct))


def check():
    answers = {
        "invoices": 3 * (5 + 5 - 2) + 7,
        "fees": 3 * -7 + 5 * 4,
        "coupons": 2 * (3 * 8 - 2 * 7) + 5 * (5 - 2 * 2),
        "credits": 2 * 9 + (9 - 2 * 2) + 2 * -3 + (9 - 4),
        "blocked": 0,
        "vacant": 0,
        "permits": 0,
        "seats": 0,
    }
    suite = tuple(stress.cases())
    assert len(suite) == 8 and suite == tuple(stress.cases())
    seen = set()
    for case, (literal, direct) in zip(suite, assignments()):
        assert type(case) is tuple and len(case) == 4
        label, source, data, expected = case
        assert type(label) is str and re.fullmatch("[a-z]+", label) and label not in seen
        seen.add(label)
        assert type(data) is dict and all(type(k) is str for k in data)
        assert prod(max(1, len(t)) for t in data.values()) <= 2048
        for table in data.values():
            assert type(table) is tuple
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
        assert literal == source
        syntax(source, data, direct)
        assert type(expected) is int and expected == answers[label], (label, expected)
    assert seen == answers.keys()


if __name__ == "__main__":
    check()
    print("Eight literal queries matched their comprehensions and hand totals.")
