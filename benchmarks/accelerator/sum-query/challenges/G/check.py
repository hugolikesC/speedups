"""Check static syntax, input bounds, hand totals and complementary comparisons."""

import ast
import builtins
import keyword
import re
import sys
from math import prod
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stress import cases


HAND = {
    "within": 11 * (2 - 1) + 3 * 3,
    "above": 7 * (2 - 1) + 15 * 3,
    "atleast": 17 * (2 - 1) + 18 * 3,
    "below": 1 * (2 - 1),
    "windows": 8 + 6 + 3,
    "chain": 7 * 5 + 2 * (6 + 16) * (5 - 2),
    "interleaved": (3 * 2 - 2 * 2) * (1000001 ** 3 + 2 * 2000001 ** 3),
    "ties": 0,
}


def field(node, rows):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert node.value.id in rows
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value < 4
    return node.value.id


def arithmetic(node, rows):
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        node = node.operand
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1
    if isinstance(node, ast.Subscript):
        field(node, rows)
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, da, ta = arithmetic(node.left, rows)
    b, db, tb = arithmetic(node.right, rows)
    return 1 + a + b, 1 + max(da, db), ta * tb if isinstance(node.op, ast.Mult) else ta + tb


def validate(source, data, direct):
    assert type(source) is str and len(source) <= 800 and source.splitlines() == [source]
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert ast.dump(call) == ast.dump(direct)
    assert isinstance(call, ast.Call) and not call.keywords
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    query, = call.args
    assert isinstance(query, ast.GeneratorExp) and 1 <= len(query.generators) <= 8

    names, tables, rows = set(), set(), set()
    for clause in query.generators:
        assert not clause.is_async
        for token in (clause.target, clause.iter):
            assert isinstance(token, ast.Name)
            name = token.id
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            assert name not in names
            names.add(name)
        tables.add(clause.iter.id)
        new = clause.target.id
        if clause.ifs:
            assert rows
            test, = clause.ifs
            assert isinstance(test, ast.Compare)
            op, = test.ops
            assert isinstance(op, (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE))
            other, = test.comparators
            pair = {field(test.left, rows | {new}), field(other, rows | {new})}
            assert len(pair) == 2 and new in pair
        rows.add(new)
    nodes, depth, terms = arithmetic(query.elt, rows)
    assert nodes <= 64 and depth <= 16 and terms <= 64

    assert type(data) is dict and set(data) == tables
    for key, table in data.items():
        assert type(key) is str and type(table) is tuple and len(table) <= 8192
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    assert prod(max(1, len(table)) for table in data.values()) <= 2048


def main():
    module = ast.parse((HERE / "stress.py").read_text(encoding="utf-8"))
    definition, = (s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "cases")
    assigned = [(s.targets[0].id, s.value) for s in definition.body
                if isinstance(s, ast.Assign) and isinstance(s.targets[0], ast.Name)]
    literals = [value for key, value in assigned if key == "source"]
    direct = [value for key, value in assigned if key == "expected"]
    batch = tuple(cases())
    assert batch == tuple(cases()) and len(batch) == len(literals) == len(direct) == 8
    results = {}
    for case, literal, calculation in zip(batch, literals, direct):
        assert type(case) is tuple and len(case) == 4
        label, source, data, expected = case
        assert type(label) is str and re.fullmatch("[a-z]{1,24}", label)
        assert label not in results
        assert isinstance(literal, ast.Constant) and literal.value == source
        validate(source, data, calculation)
        assert type(expected) is int and expected == HAND[label], (label, expected)
        results[label] = expected
    assert results == HAND
    assert results["within"] + results["above"] == 72
    assert results["atleast"] + results["below"] == 72
    assert results["within"] - results["below"] == 19
    print("Passed eight static comprehension, grammar and hand-answer checks.")


if __name__ == "__main__":
    main()
