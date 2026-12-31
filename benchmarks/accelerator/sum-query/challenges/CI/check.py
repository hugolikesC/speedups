"""Check the syntax of the handwritten functions and compare text verbatim."""

import ast
import builtins
import inspect
import keyword
import sys
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value <= 3
    return node.value.id


def arithmetic(node, variables):
    if isinstance(node, ast.Subscript):
        assert field(node) in variables
        return 1, 1, 1, 0
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        node = node.operand
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1, 0
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    n1, d1, t1, a1 = arithmetic(node.left, variables)
    n2, d2, t2, a2 = arithmetic(node.right, variables)
    terms = t1 * t2 if isinstance(node.op, ast.Mult) else t1 + t2
    return n1 + n2 + 1, max(d1, d2) + 1, terms, a1 + a2 + isinstance(node.op, ast.Add)


def grammar(call, data):
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords and len(call.args) == 1
    expr = call.args[0]
    assert isinstance(expr, ast.GeneratorExp) and 1 <= len(expr.generators) <= 8
    variables, tables = set(), set()
    for clause in expr.generators:
        assert not clause.is_async
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        assert row != table
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            assert name not in variables and name not in tables
        assert len(clause.ifs) <= int(bool(variables))
        for test in clause.ifs:
            assert isinstance(test, ast.Compare) and len(test.ops) == len(test.comparators) == 1
            assert isinstance(test.ops[0], (ast.Eq, ast.NotEq, ast.Lt, ast.Gt, ast.LtE, ast.GtE))
            a, b = field(test.left), field(test.comparators[0])
            assert (a == row and b in variables) or (b == row and a in variables)
        variables.add(row)
        tables.add(table)
    assert tables == set(data)
    nodes, depth, terms, additions = arithmetic(expr.elt, variables)
    assert nodes <= 64 and depth <= 16 and terms <= 64 and 4 <= additions <= 8
    return depth, terms, additions


def check():
    # Parse only the module's handwritten Python. The case strings remain data.
    code = inspect.getsource(cases)
    body = ast.parse(code).body[0].body
    calls = [stmt.value for stmt in body if isinstance(stmt, ast.Assign)
             and isinstance(stmt.targets[0], ast.Name) and stmt.targets[0].id == "expected"]
    samples = tuple(cases())
    assert len(calls) == len(samples) == 8 and samples == tuple(cases())
    hand = {"drift": 2 * 5, "carry": 4 + 0 + 5, "debit": 16 + 14 + 8,
            "squared": 2 * 9 + 2, "products": (108 + 36) * 4,
            "horner": 301 + 189, "wide": -(21 + 7) * 10**18, "cancel": 0}
    labels, expressions = set(), set()
    for sample, call in zip(samples, calls):
        assert type(sample) is tuple and len(sample) == 4
        label, source, data, expected = sample
        assert type(label) is str and label.isascii() and label.isidentifier()
        assert label.islower() and len(label) <= 24 and label not in labels
        labels.add(label)
        assert type(source) is str and len(source) <= 800 and source.splitlines() == [source]
        assert ast.get_source_segment(code, call) == source and source not in expressions
        expressions.add(source)
        assert type(data) is dict and all(type(name) is str for name in data)
        for rows in data.values():
            assert type(rows) is tuple
            for row in rows:
                assert type(row) is tuple and len(row) == 4
                assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
        assert prod(max(1, len(t)) for t in data.values()) <= 2048
        depth, terms, additions = grammar(call, data)
        if label == "horner":
            assert depth == 16 and additions == 8
        if label == "products":
            assert terms == 64
        assert type(expected) is int and expected == hand[label], (label, expected)
    assert labels == set(hand)


if __name__ == "__main__":
    check()
    print("All eight comprehension strings, syntax bounds and hand totals passed")
