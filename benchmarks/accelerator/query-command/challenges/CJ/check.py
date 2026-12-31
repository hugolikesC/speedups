"""Validate the restricted syntax and exhaustively check the tiny joins."""

import ast
import builtins
from itertools import product
import keyword
from math import prod
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def validate(source, data, used):
    assert type(source) is str and 0 < len(source) <= 800
    assert source.isascii() and source.isprintable()
    module = ast.parse(source)
    assert len(module.body) == 1 and isinstance(module.body[0], ast.Expr)
    call = module.body[0].value
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and len(call.args) == 1 and not call.keywords
    query = call.args[0]
    assert isinstance(query, ast.GeneratorExp) and 1 <= len(query.generators) <= 8

    def name(node):
        assert isinstance(node, ast.Name)
        key = node.id
        assert key.isidentifier() and key[0].isalpha() and not keyword.iskeyword(key)
        assert key not in used and not hasattr(builtins, key)
        used.add(key)
        return key

    def literal(node):
        assert isinstance(node, ast.Constant) and type(node.value) is int
        assert 0 <= node.value <= 1000000
        assert source[node.col_offset:node.end_col_offset] == str(node.value)
        return node.value

    def column(node):
        assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
        assert node.value.id in bindings and literal(node.slice) < 4
        return node.value.id

    bindings = {}
    for i, clause in enumerate(query.generators):
        assert not clause.is_async and len(clause.ifs) <= min(i, 1)
        current = name(clause.target)
        bindings[current] = name(clause.iter)
        if clause.ifs:
            test = clause.ifs[0]
            assert isinstance(test, ast.Compare) and len(test.ops) == 1
            assert isinstance(test.ops[0], (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE))
            left, right = column(test.left), column(test.comparators[0])
            assert left != right and current in (left, right)

    def size(node):
        if isinstance(node, ast.Subscript):
            column(node)
            return 1, 1, 1
        if isinstance(node, ast.Constant):
            literal(node)
            return 1, 1, 1
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            assert source[node.col_offset:node.end_col_offset] == "-" + str(literal(node.operand))
            return 1, 1, 1
        assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        a, h, p = size(node.left)
        b, k, q = size(node.right)
        return 1 + a + b, 1 + max(h, k), p * q if isinstance(node.op, ast.Mult) else p + q

    nodes, depth, terms = size(query.elt)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    assert type(data) is dict and set(data) == set(bindings.values())
    for table in data.values():
        assert type(table) is tuple and len(table) <= 256
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    return query, bindings


def exhaustive(query, bindings, data):
    operations = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
                  ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
                  ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge}

    def read(node):
        if isinstance(node, ast.Subscript):
            return rows[node.value.id][node.slice.value]
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            return -node.operand.value
        if isinstance(node, ast.Compare):
            return operations[type(node.ops[0])](read(node.left), read(node.comparators[0]))
        return operations[type(node.op)](read(node.left), read(node.right))

    tables = [data[key] for key in bindings.values()]
    assert prod(max(1, len(table)) for table in tables) < 100000
    filters = [test for clause in query.generators for test in clause.ifs]
    accepted = [set() for _ in tables]
    total = 0
    wide_term = False
    for combination in product(*tables):
        rows = dict(zip(bindings, combination))
        if all(read(test) for test in filters):
            term = read(query.elt)
            wide_term |= not -(2**63) <= term < 2**63
            total += term
            for seen, row in zip(accepted, combination):
                seen.add(row)

    # Each stock row uses side, height and count in its last three fields.
    # No auxiliary row has a nonzero field in the final position.
    assert any(row not in seen and row[1]**2 * row[2] * row[3] >= 2**63
               for seen, table in zip(accepted, tables) for row in table)
    return total, wide_term


def check():
    items = cases()
    assert len(items) == 8 and items == cases()
    assert len({case[0] for case in items}) == len({case[1] for case in items}) == 8
    used = set()
    answers = set()
    cancelled = False
    for case in items:
        assert type(case) is tuple and len(case) == 4
        label, source, data, expected = case
        assert type(label) is str and label.isascii() and label.isprintable() and label
        assert type(expected) is int
        query, bindings = validate(source, data, used)
        got, wide_term = exhaustive(query, bindings, data)
        assert type(got) is int and got == expected, (label, expected, got)
        cancelled |= wide_term and -(2**63) <= got < 2**63
        answers.add(got)
    assert cancelled and min(answers) < -(2**63)
    assert {0, -(2**63), 2**63} <= answers


if __name__ == "__main__":
    check()
