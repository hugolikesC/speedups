"""Validate each expression and count every qualifying tuple independently."""

import ast
import builtins
import io
from itertools import product
import keyword
from math import prod
import operator
from pathlib import Path
import sys
import tokenize

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}
TESTS = {
    ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
    ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
}


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value <= 3
    return node.value.id, node.slice.value


def shape(node, names, source):
    if isinstance(node, ast.Subscript):
        assert field(node)[0] in names
        return 1, 1, 1
    if isinstance(node, ast.BinOp):
        assert type(node.op) in OPS
        a, b, c = shape(node.left, names, source)
        x, y, z = shape(node.right, names, source)
        terms = c * z if isinstance(node.op, ast.Mult) else c + z
        return a + x + 1, max(b, y) + 1, terms
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        assert ast.get_source_segment(source, node) == "-" + str(node.operand.value)
        node = node.operand
    assert isinstance(node, ast.Constant) and type(node.value) is int
    assert 0 <= node.value <= 1000000
    return 1, 1, 1


def value(node, rows):
    if isinstance(node, ast.Subscript):
        name, index = field(node)
        return rows[name][index]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    return OPS[type(node.op)](value(node.left, rows), value(node.right, rows))


def verify(source, data):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert 0 < len(source) <= 800
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        assert token.type in (tokenize.NAME, tokenize.NUMBER, tokenize.OP,
                              tokenize.NEWLINE, tokenize.ENDMARKER)
        if token.type == tokenize.NUMBER:
            assert token.string.isdigit() and str(int(token.string)) == token.string
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert isinstance(call, ast.Call) and not call.keywords
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 8
    assert type(data) is dict

    rows, tables, filters = [], [], []
    for clause in gen.generators:
        assert not clause.is_async
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        assert row != table
        for name in (row, table):
            assert name.isascii() and name[0].isalpha() and name.isidentifier()
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            assert name not in rows and name not in tables
        assert len(clause.ifs) <= 1 and (rows or not clause.ifs)
        if clause.ifs:
            condition, = clause.ifs
            assert isinstance(condition, ast.Compare)
            op, = condition.ops
            rhs, = condition.comparators
            left, right = field(condition.left), field(rhs)
            assert ((left[0] == row and right[0] in rows)
                    or (right[0] == row and left[0] in rows))
            assert type(op) in TESTS
            filters.append((TESTS[type(op)], left, right))
        rows.append(row)
        tables.append(table)

    nodes, depth, terms = shape(gen.elt, rows, source)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    assert set(data) == set(tables)
    for records in data.values():
        assert type(records) is tuple and len(records) <= 256
        for record in records:
            assert type(record) is tuple and len(record) == 4
            assert all(type(item) is int and abs(item) <= 1000000 for item in record)

    assert prod(len(data[name]) for name in tables) < 100000
    total = 0
    for selected in product(*(data[name] for name in tables)):
        env = dict(zip(rows, selected))
        if all(test(env[a][i], env[b][j]) for test, (a, i), (b, j) in filters):
            total += value(gen.elt, env)
    return total


def check():
    batch = cases()
    assert len(batch) == 8 and batch == cases()
    labels, formulas, answers = set(), set(), set()
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, source, data, expected = case
        assert type(label) is str and label.isascii() and label.isprintable()
        assert 0 < len(label) <= 40 and label not in labels
        assert source not in formulas and type(expected) is int
        actual = verify(source, data)
        assert expected == actual, (label, expected, actual)
        labels.add(label)
        formulas.add(source)
        answers.add(actual)
    assert {-2**63, -2**63 - 1, 2**63 - 1, 0} <= answers
    assert min(answers) < -2**127 and max(answers) > 2**127 - 1


if __name__ == "__main__":
    check()
