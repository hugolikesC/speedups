"""Validate the limited grammar and enumerate the small input products."""

import ast
import builtins
from itertools import product
import keyword
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


ARITH = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}
COMPARE = {
    ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
    ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
}


def field(node, names, source):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert node.value.id in names
    index = node.slice
    assert isinstance(index, ast.Constant) and type(index.value) is int
    assert 0 <= index.value <= 3
    assert source[index.col_offset:index.end_col_offset] == str(index.value)
    return node.value.id


def inspect_arithmetic(node, names, source):
    if isinstance(node, ast.Subscript):
        field(node, names, source)
        return 1, 1, 1
    if isinstance(node, ast.BinOp):
        assert type(node.op) in ARITH
        a, h, s = inspect_arithmetic(node.left, names, source)
        b, k, t = inspect_arithmetic(node.right, names, source)
        terms = s * t if isinstance(node.op, ast.Mult) else s + t
        return a + b + 1, max(h, k) + 1, terms

    token = source[node.col_offset:node.end_col_offset]
    sign = ""
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        sign = "-"
        node = node.operand
    assert isinstance(node, ast.Constant) and type(node.value) is int
    assert 0 <= node.value <= 1000000 and token == sign + str(node.value)
    return 1, 1, 1


def inspect_query(source, data):
    assert type(source) is str and 0 < len(source) <= 800
    assert source.isascii() and source.isprintable() and "#" not in source
    call = ast.parse(source, mode="eval").body
    assert isinstance(call, ast.Call) and not call.keywords
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    query, = call.args
    assert isinstance(query, ast.GeneratorExp) and 1 <= len(query.generators) <= 8
    assert type(data) is dict and all(type(key) is str for key in data)
    rows = []
    tables = []
    guards = []
    bound = 1
    visits = 0
    for clause in query.generators:
        assert not clause.is_async and len(clause.ifs) <= 1
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        assert row != table
        for name in (row, table):
            assert name[0].isalpha() and name.isidentifier() and not keyword.iskeyword(name)
            assert name not in vars(builtins) and name not in rows and name not in tables
        entries = data[table]
        assert type(entries) is tuple and len(entries) <= 256
        for entry in entries:
            assert type(entry) is tuple and len(entry) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in entry)
        bound *= len(entries)
        visits += bound
        if clause.ifs:
            assert rows
            test, = clause.ifs
            assert isinstance(test, ast.Compare)
            op, = test.ops
            right, = test.comparators
            assert type(op) in COMPARE
            allowed = rows + [row]
            a = field(test.left, allowed, source)
            b = field(right, allowed, source)
            assert a != b and row in (a, b)
            guards.append((COMPARE[type(op)], test.left, right))
        rows.append(row)
        tables.append(table)
    assert set(data) == set(tables) and visits < 100000
    nodes, depth, terms = inspect_arithmetic(query.elt, rows, source)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    return rows, tables, guards, query.elt


def value(node, env):
    if isinstance(node, ast.Subscript):
        return env[node.value.id][node.slice.value]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    return ARITH[type(node.op)](value(node.left, env), value(node.right, env))


def check():
    suite = cases()
    assert len(suite) == 8 and suite == cases()
    assert len({label for label, _, _, _ in suite}) == 8
    assert len({source for _, source, _, _ in suite}) == 8
    totals = set()
    for label, source, data, expected in suite:
        assert type(label) is str and 0 < len(label) <= 40
        assert label.isascii() and label.isprintable() and type(expected) is int
        rows, tables, guards, expression = inspect_query(source, data)
        total = 0
        for entries in product(*(data[name] for name in tables)):
            env = dict(zip(rows, entries))
            if all(op(value(a, env), value(b, env)) for op, a, b in guards):
                total += value(expression, env)
        assert type(total) is int and total == expected, (label, total, expected)
        totals.add(total)
    limit = 2**63
    assert {limit - 1, limit, -limit, -limit - 1, 0} <= totals
    assert max(totals) >= 2**127 and min(totals) < -(2**127)


if __name__ == "__main__":
    check()
