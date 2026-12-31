"""Validate the restricted sums and enumerate their tiny physical tables."""

import ast
import builtins
from io import StringIO
from itertools import product
from keyword import iskeyword, issoftkeyword
from math import prod
import operator
from pathlib import Path
import sys
import tokenize

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def column(node, allowed):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert node.value.id in allowed
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
    return node.value.id, node.slice.value


def check_case(case, used):
    label, source, tables, expected = case
    assert type(label) is str and 0 < len(label) <= 40 and label.isascii() and label.isprintable()
    assert type(expected) is int and type(tables) is dict
    assert type(source) is str and len(source) <= 800
    assert all(32 <= ord(c) <= 126 for c in source)
    for token in tokenize.generate_tokens(StringIO(source).readline):
        if token.type == tokenize.NUMBER:
            assert token.string.isdecimal() and str(int(token.string)) == token.string
    call = ast.parse(source, mode="eval").body
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "sum"
    assert not call.keywords and len(call.args) == 1
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 8

    operators = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Gt: operator.gt,
                 ast.GtE: operator.ge, ast.Lt: operator.lt, ast.LtE: operator.le}
    bindings = []
    tests = []
    for clause in gen.generators:
        assert not clause.is_async and len(clause.ifs) <= 1
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        for name in (row, table):
            assert name.isascii() and name[0].isalpha() and name.isidentifier()
            assert not iskeyword(name) and not issoftkeyword(name)
            assert name not in vars(builtins) and name not in used
            used.add(name)
        previous = {v for v, _ in bindings}
        bindings.append((row, table))
        if clause.ifs:
            assert previous
            test = clause.ifs[0]
            assert isinstance(test, ast.Compare) and len(test.ops) == len(test.comparators) == 1
            assert type(test.ops[0]) in operators
            a, i = column(test.left, previous | {row})
            b, j = column(test.comparators[0], previous | {row})
            assert (a == row and b in previous) or (b == row and a in previous)
            tests.append((operators[type(test.ops[0])], a, i, b, j))

    assert set(tables) == {table for _, table in bindings}
    for rows in tables.values():
        assert type(rows) is tuple and len(rows) <= 256
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)

    variables = {v for v, _ in bindings}

    def inspect(node):
        if isinstance(node, ast.Subscript):
            column(node, variables)
            return 1, 1, 1
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            assert ast.get_source_segment(source, node) == "-" + str(node.operand.value)
            node = node.operand
        if isinstance(node, ast.Constant):
            assert type(node.value) is int and 0 <= node.value <= 1000000
            return 1, 1, 1
        assert isinstance(node, ast.BinOp) and type(node.op) in (ast.Add, ast.Sub, ast.Mult)
        a, h, p = inspect(node.left)
        b, k, q = inspect(node.right)
        return a + b + 1, max(h, k) + 1, p*q if isinstance(node.op, ast.Mult) else p+q

    size, depth, terms = inspect(gen.elt)
    assert size <= 95 and depth <= 32 and terms <= 64
    arithmetic = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}

    def value(node, env):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            return -node.operand.value
        if isinstance(node, ast.Subscript):
            return env[node.value.id][node.slice.value]
        return arithmetic[type(node.op)](value(node.left, env), value(node.right, env))

    names = [row for row, _ in bindings]
    groups = [tables[table] for _, table in bindings]
    assert prod(map(len, groups)) < 100000
    actual = 0
    for sample in product(*groups):
        env = dict(zip(names, sample))
        if all(op(env[a][i], env[b][j]) for op, a, i, b, j in tests):
            actual += value(gen.elt, env)
    assert actual == expected, (label, actual, expected)
    return size, terms


def main():
    examples = cases()
    assert len(examples) == 8 and examples == cases()
    assert all(type(c) is tuple and len(c) == 4 for c in examples)
    assert len({c[0] for c in examples}) == len({c[1] for c in examples}) == 8
    used = set()
    metrics = [check_case(case, used) for case in examples]
    assert max(m[0] for m in metrics) == 95
    assert max(m[1] for m in metrics) == 64
    answers = {case[3] for case in examples}
    assert {-(2**63), 2**63, 0} <= answers
    assert min(answers) < -(2**63) and max(answers) > 2**63


if __name__ == "__main__":
    main()
