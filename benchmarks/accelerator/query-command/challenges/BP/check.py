"""Validate the limited syntax and replay every matching tuple directly."""

import ast
import builtins
import keyword
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value <= 3
    return node.value.id


def measure(node, names):
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return 1, 1, 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        assert node.operand.col_offset == node.col_offset + 1
        return measure(node.operand, names)
    if isinstance(node, ast.Subscript):
        assert field(node) in names
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and type(node.op) in (ast.Add, ast.Sub, ast.Mult)
    a, b, c = measure(node.left, names)
    x, y, z = measure(node.right, names)
    terms = c * z if isinstance(node.op, ast.Mult) else c + z
    return a + x + 1, 1 + max(b, y), terms


def validate(source, data, used):
    assert type(source) is str and 0 < len(source) <= 800
    assert source.isascii() and source.isprintable() and "#" not in source
    statements = ast.parse(source).body
    assert len(statements) == 1 and isinstance(statements[0], ast.Expr)
    call = statements[0].value
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and len(call.args) == 1 and not call.keywords
    for node in ast.walk(call):
        if isinstance(node, ast.Constant):
            assert type(node.value) is int
            assert source[node.col_offset:node.end_col_offset] == str(node.value)
    query = call.args[0]
    assert isinstance(query, ast.GeneratorExp) and 1 <= len(query.generators) <= 8
    names, tables = set(), set()
    for clause in query.generators:
        assert not clause.is_async and len(clause.ifs) <= 1
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        variable, table = clause.target.id, clause.iter.id
        for name in (variable, table):
            assert name[0].isalpha() and name.isidentifier() and not keyword.iskeyword(name)
            assert name not in vars(builtins) and name not in used
            used.add(name)
        if clause.ifs:
            test = clause.ifs[0]
            assert isinstance(test, ast.Compare) and len(test.ops) == len(test.comparators) == 1
            assert type(test.ops[0]) in (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE)
            a, b = field(test.left), field(test.comparators[0])
            assert (a == variable and b in names) or (b == variable and a in names)
        names.add(variable)
        tables.add(table)
    assert type(data) is dict and set(data) == tables
    for rows in data.values():
        assert type(rows) is tuple and len(rows) <= 256
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    nodes, depth, terms = measure(query.elt, names)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    return query, terms


def replay(query, data):
    binary = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}
    compare = {
        ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
        ast.Gt: operator.gt, ast.LtE: operator.le, ast.GtE: operator.ge,
    }
    rows = {}
    visits = matches = total = largest = 0

    def number(node):
        nonlocal visits, largest
        visits += 1
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            return -node.operand.value
        if isinstance(node, ast.Subscript):
            return rows[node.value.id][node.slice.value]
        value = binary[type(node.op)](number(node.left), number(node.right))
        largest = max(largest, abs(value))
        return value

    def walk(i):
        nonlocal visits, matches, total, largest
        if i == len(query.generators):
            matches += 1
            total += number(query.elt)
            largest = max(largest, abs(total))
            return
        clause = query.generators[i]
        for row in data[clause.iter.id]:
            visits += 1
            rows[clause.target.id] = row
            if clause.ifs:
                test = clause.ifs[0]
                if not compare[type(test.ops[0])](number(test.left), number(test.comparators[0])):
                    continue
            walk(i + 1)

    walk(0)
    assert visits < 100000
    return total, matches, largest


def main():
    records = cases()
    assert len(records) == 8 and records == cases()
    assert all(type(record) is tuple and len(record) == 4 for record in records)
    assert len({record[0] for record in records}) == len({record[1] for record in records}) == 8
    used = set()
    answers, sizes = [], []
    for record, count in zip(records, (4, 5, 6, 7, 1408, 8, 6, 0)):
        label, source, data, expected = record
        assert type(label) is str and label.isascii() and label.isprintable()
        assert 0 < len(label) <= 40 and type(expected) is int
        query, terms = validate(source, data, used)
        actual, matches, largest = replay(query, data)
        assert matches == count, (label, matches, count)
        assert actual == expected, (label, actual, expected)
        assert matches == 0 or largest >= 2**63
        answers.append(actual)
        sizes.append(terms)
    assert max(sizes) == 64
    assert answers.count(0) == 4 and 1 in answers
    assert -(2**63) in answers and 2**63 in answers and min(answers) < -(2**63)


if __name__ == "__main__":
    main()
