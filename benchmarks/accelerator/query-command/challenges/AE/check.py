"""Validate the print scenarios and interpret their restricted syntax tree."""

import ast
import builtins
import keyword
import operator
import sys
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


ARITHMETIC = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}
FILTERS = {ast.Eq: operator.eq, ast.Lt: operator.lt}


def identifier(node, context):
    assert isinstance(node, ast.Name) and isinstance(node.ctx, context)
    name = node.id
    assert name.isascii() and name.isidentifier() and name[0].isalpha()
    assert not keyword.iskeyword(name) and name not in vars(builtins)
    return name


def field(node, names):
    assert isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load)
    name = identifier(node.value, ast.Load)
    assert name in names and isinstance(node.slice, ast.Constant)
    index = node.slice.value
    assert type(index) is int and 0 <= index <= 3
    return name


def arithmetic(node, names):
    # This formula uses only field leaves, a subset of the permitted grammar.
    if isinstance(node, ast.Subscript):
        field(node, names)
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and type(node.op) in ARITHMETIC
    a, b, c = arithmetic(node.left, names)
    x, y, z = arithmetic(node.right, names)
    terms = c * z if isinstance(node.op, ast.Mult) else c + z
    return 1 + a + x, 1 + max(b, y), terms


def parse(source):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 800 and '_' not in source
    call = ast.parse(source, mode="eval").body
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and len(call.args) == 1 and not call.keywords
    expr = call.args[0]
    assert isinstance(expr, ast.GeneratorExp) and 1 <= len(expr.generators) <= 8
    rows, tables = set(), set()
    for clause in expr.generators:
        assert not clause.is_async and len(clause.ifs) <= int(bool(rows))
        row = identifier(clause.target, ast.Store)
        table = identifier(clause.iter, ast.Load)
        assert row != table and {row, table}.isdisjoint(rows | tables)
        for test in clause.ifs:
            assert isinstance(test, ast.Compare) and len(test.ops) == 1
            assert type(test.ops[0]) in FILTERS
            left = field(test.left, rows | {row})
            right = field(test.comparators[0], rows | {row})
            assert (left == row) != (right == row)
        rows.add(row)
        tables.add(table)
    nodes, depth, terms = arithmetic(expr.elt, rows)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    return expr, tables


def interpret(expr, data):
    bindings = {}

    def read(node):
        if isinstance(node, ast.Subscript):
            return bindings[node.value.id][node.slice.value]
        if isinstance(node, ast.Compare):
            return FILTERS[type(node.ops[0])](read(node.left), read(node.comparators[0]))
        return ARITHMETIC[type(node.op)](read(node.left), read(node.right))

    def visit(index):
        if index == len(expr.generators):
            return read(expr.elt)
        clause = expr.generators[index]
        total = 0
        for row in data[clause.iter.id]:
            bindings[clause.target.id] = row
            if not clause.ifs or read(clause.ifs[0]):
                total += visit(index + 1)
        return total

    return visit(0)


def check():
    # Hand totals include seven valid dispatch pairs for offsetting quotes,
    # four for the mixed catalog and five for repeated savings.
    known = {
        "one-unit credit": -1000000,
        "signed minimum": -(2**63),
        "past signed maximum": 2**63,
        "offsetting quotes": 7 * 2 * 1000000,
        "missed pickups": 0,
        "no depots": 0,
        "mixed catalog": 33150 * 4 * 16 * 48,
        "repeated savings": -136125000000050 * 2 * 5 * 1000000 * 3,
    }
    samples = cases()
    assert len(samples) == len(known) == 8
    assert len({case[1] for case in samples}) == 1
    for label, source, data, expected in samples:
        assert type(label) is str and label.isascii() and label.isprintable()
        assert type(expected) is int and expected == known.pop(label), label
        expr, tables = parse(source)
        assert type(data) is dict and data.keys() == tables
        for table in data.values():
            assert type(table) is tuple and len(table) <= 256
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(x) is int and abs(x) <= 1000000 for x in row)
        sizes = [len(data[c.iter.id]) for c in expr.generators]
        visits = sum(prod(sizes[:i]) for i in range(1, len(sizes) + 1))
        assert visits + prod(sizes) < 100000
        assert interpret(expr, data) == expected, label
    assert not known
    print("All eight syntax, shape and arithmetic checks passed.")


if __name__ == "__main__":
    check()
