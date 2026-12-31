"""Inspect each static formula and count complete tuples with exact integers."""

import ast
import builtins
from itertools import product
from keyword import iskeyword
import operator
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def decimal(source, node):
    assert isinstance(node, ast.Constant) and type(node.value) is int
    assert 0 <= node.value <= 1000000
    assert source[node.col_offset:node.end_col_offset] == str(node.value)
    return node.value


def field(source, node, rows):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    name = node.value.id
    assert name in rows
    index = decimal(source, node.slice)
    assert index < 4
    return name, index


def shape(source, node, rows):
    if isinstance(node, ast.Subscript):
        field(source, node, rows)
        return 1, 1, 1
    if isinstance(node, ast.Constant):
        decimal(source, node)
        return 1, 1, 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        value = decimal(source, node.operand)
        assert source[node.col_offset:node.end_col_offset] == "-" + str(value)
        return 1, 1, 1
    assert isinstance(node, ast.BinOp)
    assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, h, x = shape(source, node.left, rows)
    b, k, y = shape(source, node.right, rows)
    terms = x * y if isinstance(node.op, ast.Mult) else x + y
    return a + b + 1, max(h, k) + 1, terms


def inspect_query(source, data, names):
    comparisons = {
        ast.Eq: operator.eq, ast.NotEq: operator.ne,
        ast.Lt: operator.lt, ast.LtE: operator.le,
        ast.Gt: operator.gt, ast.GtE: operator.ge,
    }
    assert type(source) is str and 0 < len(source) <= 800
    assert re.fullmatch(r"[A-Za-z0-9_ ()\[\]+*!=<>-]+", source)
    call = ast.parse(source, mode="eval").body
    assert isinstance(call, ast.Call) and not call.keywords and len(call.args) == 1
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 8
    tables = {}
    tests = []
    visits, width = 0, 1
    for clause in gen.generators:
        assert not clause.is_async and len(clause.ifs) <= int(bool(tables))
        for node in (clause.target, clause.iter):
            assert isinstance(node, ast.Name)
            name = node.id
            assert name[0].isalpha() and name.isascii() and name.isidentifier()
            assert not iskeyword(name) and name not in vars(builtins) and name not in names
            names.add(name)
        row, table = clause.target.id, clause.iter.id
        assert table in data
        tables[row] = table
        width *= len(data[table])
        visits += width
        for test in clause.ifs:
            assert isinstance(test, ast.Compare) and len(test.ops) == len(test.comparators) == 1
            assert type(test.ops[0]) in comparisons
            a, i = field(source, test.left, tables)
            b, j = field(source, test.comparators[0], tables)
            assert (a == row) != (b == row)
            tests.append((a, i, comparisons[type(test.ops[0])], b, j))
    assert visits < 100000 and set(tables.values()) == set(data)
    size, depth, terms = shape(source, gen.elt, tables)
    assert size <= 95 and depth <= 32 and terms <= 64
    return tables, tests, gen.elt


def compute(node, rows, products):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    if isinstance(node, ast.Subscript):
        return rows[node.value.id][node.slice.value]
    left = compute(node.left, rows, products)
    right = compute(node.right, rows, products)
    if isinstance(node.op, ast.Add):
        return left + right
    if isinstance(node.op, ast.Sub):
        return left - right
    result = left * right
    products.append(result)
    return result


def oracle(data, tables, tests, expression):
    products = []
    total = 0
    for selected in product(*(data[name] for name in tables.values())):
        rows = dict(zip(tables, selected))
        if all(compare(rows[a][i], rows[b][j]) for a, i, compare, b, j in tests):
            total += compute(expression, rows, products)
    return total, min(products, default=0)


def main():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and batch == cases()
    labels, names, sources, answers = set(), set(), set(), set()
    wide_to_small = False
    limit = 2**63
    for entry in batch:
        assert type(entry) is tuple and len(entry) == 4
        label, source, data, expected = entry
        assert type(label) is str and label.isascii() and label.isprintable()
        assert 0 < len(label) <= 40 and label not in labels and source not in sources
        labels.add(label)
        sources.add(source)
        assert type(expected) is int and type(data) is dict
        for name, table in data.items():
            assert type(name) is str and type(table) is tuple and len(table) <= 256
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(x) is int and abs(x) <= 1000000 for x in row)
        parsed = inspect_query(source, data, names)
        value, minimum = oracle(data, *parsed)
        assert type(value) is int and value == expected, (label, value, expected)
        answers.add(value)
        if minimum < -limit and -limit <= value < limit:
            wide_to_small = True
    assert wide_to_small and {-limit, limit - 1, -limit - 1, 0} <= answers
    assert max(answers) >= limit


if __name__ == "__main__":
    main()
