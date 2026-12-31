"""Check syntax and hand totals without executing source strings."""

import ast
import builtins
import keyword
import sys
from math import prod
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from stress import cases


def identifier(node):
    assert isinstance(node, ast.Name)
    name = node.id
    assert name.isascii() and name.isidentifier() and not name.startswith("_")
    assert not keyword.iskeyword(name) and name not in vars(builtins)
    return name


def field(node):
    assert isinstance(node, ast.Subscript)
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
    return identifier(node.value)


def arithmetic(node, rows):
    """Return node count, depth and term count prior to collection."""
    if isinstance(node, ast.Subscript):
        assert field(node) in rows
        return 1, 1, 1
    if isinstance(node, ast.BinOp):
        assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        nl, dl, tl = arithmetic(node.left, rows)
        nr, dr, tr = arithmetic(node.right, rows)
        terms = tl * tr if isinstance(node.op, ast.Mult) else tl + tr
        return nl + nr + 1, max(dl, dr) + 1, terms
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        node = node.operand
    assert isinstance(node, ast.Constant)
    assert type(node.value) is int and 0 <= node.value <= 1_000_000
    return 1, 1, 1


def check_query(source, direct, data):
    assert type(source) is str and source.isascii() and len(source) <= 800
    assert "\n" not in source and "\r" not in source
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert ast.dump(call) == ast.dump(direct)
    assert isinstance(call, ast.Call) and not call.keywords
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    expr, = call.args
    assert isinstance(expr, ast.GeneratorExp) and len(expr.generators) == 8
    rows, tables = set(), set()
    for clause in expr.generators:
        assert not clause.is_async
        row, table = identifier(clause.target), identifier(clause.iter)
        assert row != table and not ({row, table} & (rows | tables))
        assert len(clause.ifs) <= int(bool(rows))
        if clause.ifs:
            test, = clause.ifs
            assert isinstance(test, ast.Compare)
            op, = test.ops
            assert isinstance(op, (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE))
            other, = test.comparators
            a, b = field(test.left), field(other)
            assert (a == row and b in rows) or (b == row and a in rows)
        rows.add(row)
        tables.add(table)
    assert type(data) is dict and set(data) == tables
    for name, table in data.items():
        assert type(name) is str and type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert prod(max(1, len(table)) for table in data.values()) <= 2048
    nodes, depth, terms = arithmetic(expr.elt, rows)
    assert nodes <= 64 and depth <= 16 and terms <= 64
    return terms


def main():
    # Inspect the already handwritten calls in yield order.
    module = ast.parse((HERE / "stress.py").read_text(encoding="utf-8"))
    fn, = (s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "cases")
    calls = [s.value for s in fn.body if isinstance(s, ast.Assign)
             and isinstance(s.targets[0], ast.Name) and s.targets[0].id == "expected"]
    examples = tuple(cases())
    assert examples == tuple(cases())
    assert len(examples) == len(calls) == 8
    answers = {}
    terms = {}
    for case, direct in zip(examples, calls):
        assert type(case) is tuple and len(case) == 4
        label, source, data, expected = case
        assert type(label) is str and label.isascii() and label.isidentifier()
        assert label.islower() and not keyword.iskeyword(label) and label not in answers
        assert type(expected) is int
        terms[label] = check_query(source, direct, data)
        answers[label] = expected

    assert terms["expanded"] == 64
    # Count matching paths or component multiplicities by hand.
    hand = {
        "multiplicity": 512 * (8 + 8 - 3 - 4),
        "emptygap": 0,
        "relay": 2 * 3 * 5 - 2 * 7,
        "star": -3 * (36 + 12),
        "islands": 3 * 2 * (5 * 3 + 3 * 1),
        "blocked": 0,
        "balanced": 32 * 3 * 3 * (-6),
        "expanded": -8 * 10**36,
    }
    assert answers == hand, (answers, hand)


if __name__ == "__main__":
    main()
