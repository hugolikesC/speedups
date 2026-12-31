"""Check the input grammar and sum every matching tuple with Python integers."""

import ast
import builtins
import keyword
import operator
import sys
import tokenize
from io import StringIO
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def field(node, names):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert node.value.id in names
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value < 4
    return node.value.id


def arithmetic(node, names):
    if isinstance(node, ast.BinOp):
        assert type(node.op) in (ast.Add, ast.Sub, ast.Mult)
        nl, dl, tl = arithmetic(node.left, names)
        nr, dr, tr = arithmetic(node.right, names)
        terms = tl * tr if isinstance(node.op, ast.Mult) else tl + tr
        return 1 + nl + nr, 1 + max(dl, dr), terms
    if isinstance(node, ast.Subscript):
        field(node, names)
    else:
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            assert node.operand.col_offset == node.col_offset + 1
            node = node.operand
        assert isinstance(node, ast.Constant) and type(node.value) is int
        assert 0 <= node.value <= 1000000
    return 1, 1, 1


def validate(source, data):
    assert type(source) is str and 0 < len(source) <= 800
    assert source.isascii() and source.isprintable()
    for token in tokenize.generate_tokens(StringIO(source).readline):
        if token.type == tokenize.NUMBER:
            assert token.string.isdecimal() and token.string == str(int(token.string))
        assert token.type != tokenize.COMMENT

    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert isinstance(call, ast.Call) and not call.keywords
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 8

    variables, tables = set(), set()
    for clause in gen.generators:
        assert not clause.is_async
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        name, table = clause.target.id, clause.iter.id
        assert name != table
        for ident in (name, table):
            assert ident[0].isalpha() and not keyword.iskeyword(ident)
            assert not hasattr(builtins, ident) and ident not in variables | tables
        assert len(clause.ifs) <= 1
        if clause.ifs:
            test, = clause.ifs
            assert isinstance(test, ast.Compare) and len(test.ops) == 1
            assert type(test.ops[0]) in (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE)
            owners = {field(side, variables | {name})
                      for side in (test.left, test.comparators[0])}
            assert name in owners and len(owners) == 2
        variables.add(name)
        tables.add(table)

    assert type(data) is dict and set(data) == tables
    for rows in data.values():
        assert type(rows) is tuple and len(rows) <= 256
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(value) is int and abs(value) <= 1000000 for value in row)
    size, depth, terms = arithmetic(gen.elt, variables)
    assert size <= 95 and depth <= 32 and terms <= 64
    return gen


def exhaustive(gen, data):
    arithmetic_ops = {ast.Mult: operator.mul, ast.Add: operator.add, ast.Sub: operator.sub}
    comparisons = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
                   ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge}
    names = [clause.target.id for clause in gen.generators]
    tables = [data[clause.iter.id] for clause in gen.generators]
    tests = [test for clause in gen.generators for test in clause.ifs]
    assert sum(prod(map(len, tables[:k])) for k in range(1, len(tables) + 1)) < 100000

    def read(node):
        if isinstance(node, ast.Subscript):
            return binding[node.value.id][node.slice.value]
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            return -node.operand.value
        return arithmetic_ops[type(node.op)](read(node.left), read(node.right))

    total = peak = 0
    for rows in product(*tables):
        binding = dict(zip(names, rows))
        if all(comparisons[type(t.ops[0])](read(t.left), read(t.comparators[0]))
               for t in tests):
            total += read(gen.elt)
            peak = max(peak, abs(total))
    return total, peak


def main():
    entries = cases()
    assert len(entries) == 8 and entries == cases()
    labels, totals = set(), set()
    zero_peak = 0
    for index, entry in enumerate(entries):
        assert type(entry) is tuple and len(entry) == 4
        label, source, data, expected = entry
        assert type(label) is str and 0 < len(label) <= 32
        assert label.isascii() and label.isprintable() and label not in labels
        assert all((source, data) != old[1:3] for old in entries[:index])
        assert type(expected) is int
        actual, peak = exhaustive(validate(source, data), data)
        assert type(actual) is int and actual == expected, label
        labels.add(label)
        totals.add(actual)
        if not actual:
            zero_peak = max(zero_peak, peak)
    assert zero_peak > 2**128
    assert {-2**63, 2**63 - 1, 2**63} <= totals
    assert min(totals) < -2**63 and max(totals) > 2**128
    print("All eight formulas and their exact totals passed exhaustive checks.")


if __name__ == "__main__":
    main()
