"""Validate static expressions and check totals by exhaustive row pairing."""

import ast
import builtins
import keyword
import operator
import re
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


ARITH = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}
COMPARE = {
    ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
    ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
}


def identifier(node, used):
    assert isinstance(node, ast.Name)
    name = node.id
    assert re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name)
    assert not keyword.iskeyword(name) and not hasattr(builtins, name)
    assert name not in used
    used.add(name)
    return name


def field(node, source):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant)
    name, index = node.value.id, node.slice.value
    assert type(index) is int and 0 <= index <= 3
    assert source[node.col_offset:node.end_col_offset] == f"{name}[{index}]"
    return name, index


def arithmetic(node, source, names, depth=1):
    """Check the arithmetic grammar and count fully distributed terms."""
    assert depth <= 32
    if isinstance(node, ast.Subscript):
        assert field(node, source)[0] in names
        return 1
    if isinstance(node, ast.BinOp):
        assert type(node.op) in ARITH
        a = arithmetic(node.left, source, names, depth + 1)
        b = arithmetic(node.right, source, names, depth + 1)
        return a * b if isinstance(node.op, ast.Mult) else a + b
    negative = isinstance(node, ast.UnaryOp)
    if negative:
        assert isinstance(node.op, ast.USub)
    number = node.operand if negative else node
    assert isinstance(number, ast.Constant) and type(number.value) is int
    assert 0 <= number.value <= 1_000_000
    expected = ("-" if negative else "") + str(number.value)
    assert source[node.col_offset:node.end_col_offset] == expected
    return 1


def validate(source, data):
    assert type(source) is str and 0 < len(source) <= 800
    assert source.isascii() and source.isprintable() and "#" not in source
    call = ast.parse(source, mode="eval").body
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and len(call.args) == 1 and not call.keywords
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 8
    assert type(data) is dict
    names, used, guards = {}, set(), []
    for clause in gen.generators:
        assert not clause.is_async and len(clause.ifs) <= int(bool(names))
        name = identifier(clause.target, used)
        table = identifier(clause.iter, used)
        rows = data[table]
        assert type(rows) is tuple and len(rows) <= 256
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        if clause.ifs:
            cond = clause.ifs[0]
            assert isinstance(cond, ast.Compare) and len(cond.ops) == 1
            left = field(cond.left, source)
            right = field(cond.comparators[0], source)
            assert ((left[0] == name and right[0] in names) or
                    (right[0] == name and left[0] in names))
            guards.append((left, COMPARE[type(cond.ops[0])], right))
        names[name] = table
    assert set(data) == set(names.values())
    assert sum(1 for _ in ast.walk(gen.elt)) <= 95
    assert arithmetic(gen.elt, source, names) <= 64
    return gen.elt, names, guards


def value(node, rows):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    if isinstance(node, ast.Subscript):
        return rows[node.value.id][node.slice.value]
    return ARITH[type(node.op)](value(node.left, rows), value(node.right, rows))


def direct(source, data):
    expr, names, guards = validate(source, data)
    tables = [data[table] for table in names.values()]
    visits = prod(map(len, tables))
    assert visits < 100_000
    total = peak = 0
    for group in product(*tables):
        rows = dict(zip(names, group))
        if all(op(rows[a][i], rows[b][j]) for (a, i), op, (b, j) in guards):
            term = value(expr, rows)
            total += term
            peak = max(peak, abs(term), abs(total))
    return total, peak, visits


def main():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8
    labels, sources, totals = set(), set(), set()
    max_visits = 0
    for case in suite:
        assert type(case) is tuple and len(case) == 4
        label, source, data, expected = case
        assert type(label) is str and 0 < len(label) <= 32
        assert label.isascii() and label.isprintable() and label not in labels
        assert source not in sources and type(expected) is int
        labels.add(label)
        sources.add(source)
        actual, peak, visits = direct(source, data)
        assert type(actual) is int and actual == expected, (label, expected, actual)
        if visits:
            assert peak >= 2**63, label
        max_visits = max(visits, max_visits)
        totals.add(actual)
    assert {-(2**63) - 1, -(2**63), 2**63 - 1} <= totals
    assert max(totals) >= 2**63
    print(f"Verified {len(suite)} cases. Largest Cartesian product used {max_visits} visits.")


if __name__ == "__main__":
    main()
