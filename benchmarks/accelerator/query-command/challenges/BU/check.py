"""Validate the grammar and exhaustively interpret the small stock reports."""

import ast
import builtins
from itertools import product
from keyword import iskeyword
from math import prod
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def field(node, source):
    assert type(node) is ast.Subscript and type(node.value) is ast.Name
    assert type(node.slice) is ast.Constant and type(node.slice.value) is int
    index = node.slice.value
    assert 0 <= index <= 3 and ast.get_source_segment(source, node.slice) == str(index)
    return node.value.id, index


def dimensions(node, source, variables):
    if type(node) is ast.Subscript:
        assert field(node, source)[0] in variables
        return 1, 1, 1
    if type(node) in (ast.Constant, ast.UnaryOp):
        literal = node
        if type(node) is ast.UnaryOp:
            assert type(node.op) is ast.USub
            literal = node.operand
        assert type(literal) is ast.Constant and type(literal.value) is int
        assert 0 <= literal.value <= 1000000
        spelling = ("-" if literal is not node else "") + str(literal.value)
        assert ast.get_source_segment(source, node) == spelling
        return 1, 1, 1
    assert type(node) is ast.BinOp and type(node.op) in (ast.Add, ast.Sub, ast.Mult)
    nl, dl, tl = dimensions(node.left, source, variables)
    nr, dr, tr = dimensions(node.right, source, variables)
    terms = tl * tr if type(node.op) is ast.Mult else tl + tr
    return 1 + nl + nr, 1 + max(dl, dr), terms


def inspect_query(source):
    assert type(source) is str and 0 < len(source) <= 800
    assert source.isascii() and source.isprintable()
    module = ast.parse(source)
    assert len(module.body) == 1 and type(module.body[0]) is ast.Expr
    call = module.body[0].value
    assert type(call) is ast.Call and type(call.func) is ast.Name
    assert call.func.id == "sum" and not call.keywords and len(call.args) == 1
    gen = call.args[0]
    assert type(gen) is ast.GeneratorExp and 1 <= len(gen.generators) <= 8

    variables, tables, tests = [], [], []
    for clause in gen.generators:
        assert not clause.is_async and len(clause.ifs) <= 1
        assert type(clause.target) is ast.Name and type(clause.iter) is ast.Name
        variable, table = clause.target.id, clause.iter.id
        assert variable != table
        for name in (variable, table):
            assert name.isascii() and name.isidentifier() and name[0].isalpha()
            assert not iskeyword(name) and not hasattr(builtins, name)
            assert name not in variables and name not in tables
        if clause.ifs:
            test, = clause.ifs
            assert variables and type(test) is ast.Compare
            assert len(test.ops) == len(test.comparators) == 1
            op = type(test.ops[0])
            assert op in (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE)
            a, i = field(test.left, source)
            b, j = field(test.comparators[0], source)
            assert (a == variable and b in variables) or (b == variable and a in variables)
            tests.append((a, i, op, b, j))
        variables.append(variable)
        tables.append(table)
    nodes, depth, terms = dimensions(gen.elt, source, variables)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    return variables, tables, tests, gen.elt


def amount(node, rows):
    if type(node) is ast.Subscript:
        return rows[node.value.id][node.slice.value]
    if type(node) is ast.Constant:
        return node.value
    if type(node) is ast.UnaryOp:
        return -node.operand.value
    left = amount(node.left, rows)
    right = amount(node.right, rows)
    if type(node.op) is ast.Add:
        return left + right
    if type(node.op) is ast.Sub:
        return left - right
    return left * right


def compare(a, op, b):
    if op is ast.Eq:
        return a == b
    if op is ast.NotEq:
        return a != b
    if op is ast.Lt:
        return a < b
    if op is ast.LtE:
        return a <= b
    if op is ast.Gt:
        return a > b
    return a >= b


def check_one(source, data):
    variables, tables, tests, expr = inspect_query(source)
    assert type(data) is dict and set(data) == set(tables)
    for rows in data.values():
        assert type(rows) is tuple and len(rows) <= 256
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
    selections = [data[name] for name in tables]
    assert prod(map(len, selections)) * len(tables) < 100000
    total = peak = 0
    for chosen in product(*selections):
        rows = dict(zip(variables, chosen))
        if all(compare(rows[a][i], op, rows[b][j]) for a, i, op, b, j in tests):
            value = amount(expr, rows)
            total += value
            peak = max(peak, abs(value))
    return total, peak


def main():
    examples = cases()
    assert len(examples) == 8
    labels, inputs, answers = set(), set(), set()
    edge = 2**63
    cancellation = False
    for item in examples:
        assert type(item) is tuple and len(item) == 4
        label, source, data, expected = item
        assert type(label) is str and 0 < len(label) <= 36
        assert label.isascii() and label.isprintable() and label not in labels
        labels.add(label)
        assert type(expected) is int
        actual, peak = check_one(source, data)
        assert actual == expected, (label, actual, expected)
        key = source, tuple(sorted(data.items()))
        assert key not in inputs
        inputs.add(key)
        answers.add(actual)
        if -edge <= actual < edge and peak > edge:
            cancellation = True
    assert cancellation and {-edge - 1, -edge, 0, edge - 1, edge} <= answers
    print("All eight exact totals and query schemas agree.")


if __name__ == "__main__":
    main()
