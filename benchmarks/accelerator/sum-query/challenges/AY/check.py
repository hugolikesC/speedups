"""Validate the eight examples without executing the expression strings."""

import ast
import builtins
import inspect
import keyword
from math import prod
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


# Independently reduced sums, with repeated physical rows counted separately.
ANSWERS = {
    "single": -1,
    "duplicates": 2 * 26 - 6,
    "strict": 3 * -3,
    "inclusive": (-2 - 4) * (3 - 2),
    "constant": 2 * 2 * -7,
    "nomatch": 0,
    "cancel": -1 * 1 * 1 * 1 * 2 * 1,
    "wide": 10 ** 48,
}


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value <= 3
    return node.value.id


def arithmetic(node, rows):
    """Return node count, depth and number of terms before cancellation."""
    if isinstance(node, ast.Subscript):
        assert field(node) in rows
        return 1, 1, 1
    if isinstance(node, ast.BinOp):
        assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        nl, dl, tl = arithmetic(node.left, rows)
        nr, dr, tr = arithmetic(node.right, rows)
        terms = tl * tr if isinstance(node.op, ast.Mult) else tl + tr
        return 1 + nl + nr, 1 + max(dl, dr), terms
    size = 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        node = node.operand
        size = 2
    assert isinstance(node, ast.Constant) and type(node.value) is int
    assert 0 <= node.value <= 1000000
    return size, size, 1


def check_expression(source, handwritten, data):
    assert type(source) is str and 0 < len(source) <= 800
    assert source.isascii() and source.splitlines() == [source]
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    query = statement.value
    assert ast.dump(query) == ast.dump(handwritten)
    assert isinstance(query, ast.Call) and isinstance(query.func, ast.Name)
    assert query.func.id == "sum" and not query.keywords
    body, = query.args
    assert isinstance(body, ast.GeneratorExp) and 1 <= len(body.generators) <= 8
    rows, tables, comparisons = set(), set(), set()
    for clause in body.generators:
        assert not clause.is_async
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        assert row != table
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            assert name not in rows and name not in tables
        if clause.ifs:
            condition, = clause.ifs
            assert isinstance(condition, ast.Compare)
            op, = condition.ops
            assert isinstance(op, (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE))
            comparisons.add(type(op))
            right, = condition.comparators
            lhs, rhs = field(condition.left), field(right)
            assert (lhs == row and rhs in rows) or (rhs == row and lhs in rows)
        rows.add(row)
        tables.add(table)
    assert tables == set(data)
    nodes, depth, terms = arithmetic(body.elt, rows)
    assert nodes <= 64 and depth <= 16 and 1 <= terms <= 64
    return terms, comparisons


def check_data(data):
    assert type(data) is dict and all(type(name) is str for name in data)
    assert any(len(table) == 1 for table in data.values())
    assert prod(max(1, len(table)) for table in data.values()) <= 2048
    for table in data.values():
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(value) is int and -1000000 <= value < 0 for value in row)


def main():
    examples = list(cases())
    assert len(examples) == 8 and examples == list(cases())
    function, = ast.parse(inspect.getsource(cases)).body
    assignments = [
        node for node in function.body if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
    ]
    literals = [node.value for node in assignments if node.targets[0].id == "source"]
    formulas = [node.value for node in assignments if node.targets[0].id == "expected"]
    assert len(literals) == len(formulas) == len(examples)
    labels, sources, operators = set(), set(), set()
    for item, literal, formula in zip(examples, literals, formulas):
        assert type(item) is tuple and len(item) == 4
        label, source, data, expected = item
        assert type(label) is str and label.isascii() and label.isidentifier()
        assert label.islower() and not keyword.iskeyword(label)
        assert label not in labels and source not in sources
        labels.add(label)
        sources.add(source)
        assert isinstance(literal, ast.Constant) and source == literal.value
        assert type(expected) is int and expected == ANSWERS[label], label
        check_data(data)
        terms, comparisons = check_expression(source, formula, data)
        if label == "cancel":
            assert terms == 64
        operators.update(comparisons)
    assert labels == set(ANSWERS)
    assert operators == {ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE}


if __name__ == "__main__":
    main()
