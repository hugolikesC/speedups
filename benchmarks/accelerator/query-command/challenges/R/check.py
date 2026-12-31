"""Check the fixed syntax and enumerate the small physical row products."""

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


COMPARE = {
    ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt,
    ast.GtE: operator.ge, ast.Eq: operator.eq, ast.NotEq: operator.ne,
}
ARITH = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}


def identifier(node, used):
    assert type(node) is ast.Name
    name = node.id
    assert name[0].isalpha() and name.isascii() and name.isidentifier()
    assert name not in used and not keyword.iskeyword(name) and not hasattr(builtins, name)
    used.add(name)
    return name


def column(source, node, known):
    assert type(node) is ast.Subscript and type(node.value) is ast.Name
    assert node.value.id in known and type(node.slice) is ast.Constant
    index = node.slice.value
    assert type(index) is int and 0 <= index <= 3
    assert ast.get_source_segment(source, node.slice) == str(index)
    return node.value.id


def shape(source, node, known):
    if type(node) is ast.Subscript:
        column(source, node, known)
        return 1, 1, 1
    if type(node) in (ast.Constant, ast.UnaryOp):
        negative = type(node) is ast.UnaryOp
        if negative:
            assert type(node.op) is ast.USub and type(node.operand) is ast.Constant
        value = node.operand.value if negative else node.value
        assert type(value) is int and 0 <= value <= 1000000
        assert ast.get_source_segment(source, node) == ("-" if negative else "") + str(value)
        return 1, 1, 1
    assert type(node) is ast.BinOp and type(node.op) in ARITH
    ln, ld, lt = shape(source, node.left, known)
    rn, rd, rt = shape(source, node.right, known)
    return 1 + ln + rn, 1 + max(ld, rd), lt * rt if type(node.op) is ast.Mult else lt + rt


def verify(source, data, used):
    assert type(source) is str and 0 < len(source) <= 800
    assert source.isascii() and source.isprintable() and "#" not in source
    statement, = ast.parse(source).body
    assert type(statement) is ast.Expr
    call = statement.value
    assert type(call) is ast.Call and not call.keywords
    assert type(call.func) is ast.Name and call.func.id == "sum"
    gen, = call.args
    assert type(gen) is ast.GeneratorExp and 1 <= len(gen.generators) <= 8
    names, tables, filters = [], {}, []
    for clause in gen.generators:
        assert not clause.is_async and len(clause.ifs) <= int(bool(names))
        row = identifier(clause.target, used)
        table = identifier(clause.iter, used)
        names.append(row)
        tables[table] = data[table]
        for cond in clause.ifs:
            assert type(cond) is ast.Compare and len(cond.ops) == len(cond.comparators) == 1
            assert type(cond.ops[0]) in COMPARE
            lhs = column(source, cond.left, names)
            rhs = column(source, cond.comparators[0], names)
            assert lhs != rhs and row in (lhs, rhs)
            filters.append(cond)
    assert type(data) is dict and set(data) == set(tables)
    nodes, depth, terms = shape(source, gen.elt, names)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    for table in tables.values():
        assert type(table) is tuple and len(table) <= 256
        for record in table:
            assert type(record) is tuple and len(record) == 4
            assert all(type(field) is int and abs(field) <= 1000000 for field in record)
    assert prod(map(len, tables.values())) * (1 + nodes + 3 * len(filters)) < 100000
    return names, tables.values(), filters, gen.elt


def amount(node, env):
    if type(node) is ast.Subscript:
        return env[node.value.id][node.slice.value]
    if type(node) is ast.Constant:
        return node.value
    if type(node) is ast.UnaryOp:
        return -node.operand.value
    return ARITH[type(node.op)](amount(node.left, env), amount(node.right, env))


def exhaustive(names, tables, filters, expr):
    total = peak = 0
    for selection in product(*tables):
        env = dict(zip(names, selection))
        for cond in filters:
            left, right = amount(cond.left, env), amount(cond.comparators[0], env)
            if not COMPARE[type(cond.ops[0])](left, right):
                break
        else:
            value = amount(expr, env)
            total += value
            peak = max(peak, abs(value), abs(total))
    return total, peak


def main():
    records = cases()
    assert len(records) == 8 and records == cases()
    labels, sources, used, answers = set(), set(), set(), set()
    wide_then_small = False
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, source, data, expected = record
        assert type(label) is str and 0 < len(label) <= 40
        assert label.isascii() and label.isprintable() and label not in labels
        assert source not in sources and type(expected) is int
        labels.add(label)
        sources.add(source)
        got, peak = exhaustive(*verify(source, data, used))
        assert got == expected, (label, got, expected)
        answers.add(got)
        wide_then_small |= peak > 2**63 and abs(got) < 2**63
    assert wide_then_small and {0, -(2**63), 2**63, -(2**63)-1} <= answers
    print("Verified all eight queries")


if __name__ == "__main__":
    main()
