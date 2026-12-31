"""Validate the limited syntax and count complete tuples independently."""

import ast
import builtins
from itertools import product
from keyword import iskeyword
from math import prod
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def identifier(node, seen):
    assert isinstance(node, ast.Name)
    name = node.id
    assert name.isascii() and name.isidentifier() and name[0].isalpha()
    assert not iskeyword(name) and name not in vars(builtins) and name not in seen
    seen.add(name)
    return name


def number(node, source):
    assert isinstance(node, ast.Constant) and type(node.value) is int
    assert 0 <= node.value <= 1_000_000
    assert ast.get_source_segment(source, node) == str(node.value)
    return node.value


def field(node, rows, source):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    index = number(node.slice, source)
    assert node.value.id in rows and index <= 3
    return node.value.id, index


def shape(node, rows, source):
    if isinstance(node, ast.Subscript):
        field(node, rows, source)
        return 1, 1, 1
    if isinstance(node, ast.Constant):
        number(node, source)
        return 1, 1, 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        value = number(node.operand, source)
        assert ast.get_source_segment(source, node) == "-" + str(value)
        return 2, 2, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, b, c = shape(node.left, rows, source)
    d, e, f = shape(node.right, rows, source)
    return 1 + a + d, 1 + max(b, e), c * f if isinstance(node.op, ast.Mult) else c + f


def parse(source, data, seen):
    assert type(source) is str and 1 <= len(source) <= 800
    assert source.isascii() and source.isprintable() and source == source.strip()
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    query = statement.value
    assert isinstance(query, ast.Call) and ast.get_source_segment(source, query) == source
    assert isinstance(query.func, ast.Name) and query.func.id == "sum" and not query.keywords
    gen, = query.args
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 8
    assert type(data) is dict
    operations = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
                  ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge}
    bindings, predicates = {}, []
    for clause in gen.generators:
        assert not clause.is_async and len(clause.ifs) <= int(bool(bindings))
        variable = identifier(clause.target, seen)
        table = identifier(clause.iter, seen)
        assert table in data
        bindings[variable] = table
        if clause.ifs:
            condition, = clause.ifs
            assert isinstance(condition, ast.Compare)
            op, = condition.ops
            cmp_right, = condition.comparators
            left = field(condition.left, bindings, source)
            right = field(cmp_right, bindings, source)
            assert (left[0] == variable) != (right[0] == variable)
            predicates.append((operations[type(op)], left, right))
    assert set(data) == set(bindings.values())
    for table in data.values():
        assert type(table) is tuple and len(table) <= 256
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    size, depth, terms = shape(gen.elt, bindings, source)
    assert size <= 95 and depth <= 32 and 1 <= terms <= 64
    return bindings, predicates, gen.elt


def exhaustive(data, bindings, predicates, expr):
    # Treat all rows as independent choices and test the filters only
    # after choosing a complete tuple. Use the original arithmetic tree.
    tables = [data[name] for name in bindings.values()]
    assert prod(map(len, tables)) < 100_000
    visits = 0

    def value(node, row):
        nonlocal visits
        visits += 1
        if isinstance(node, ast.Subscript):
            return row[node.value.id][node.slice.value]
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            return -node.operand.value
        a, b = value(node.left, row), value(node.right, row)
        if isinstance(node.op, ast.Add):
            return a + b
        if isinstance(node.op, ast.Sub):
            return a - b
        return a * b

    total = 0
    for chosen in product(*tables):
        row = dict(zip(bindings, chosen))
        visits += 1 + len(predicates)
        if all(compare(row[a][i], row[b][j]) for compare, (a, i), (b, j) in predicates):
            total += value(expr, row)
        assert visits < 100_000
    return total


def check():
    jobs = cases()
    assert len(jobs) == 8 and jobs == cases()
    labels, sources, names, answers = set(), set(), set(), set()
    for job in jobs:
        assert type(job) is tuple and len(job) == 4
        label, source, data, expected = job
        assert type(label) is str and label.isascii() and label.isprintable()
        assert 0 < len(label) <= 40 and label not in labels and source not in sources
        assert type(expected) is int
        labels.add(label)
        sources.add(source)
        parsed = parse(source, data, names)
        assert exhaustive(data, *parsed) == expected, label
        answers.add(expected)
    assert {-(1 << 63), 1 << 63, 0} <= answers
    assert min(answers) < -(1 << 63)


if __name__ == "__main__":
    check()
