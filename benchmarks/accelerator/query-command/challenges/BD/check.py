"""Validate the query subset and enumerate physical matches with Python ints."""

import ast
import builtins
import keyword
import operator
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


ARITH = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}
COMPARE = {
    ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
    ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
}


def validate(source, data):
    assert type(source) is str and 0 < len(source) <= 800
    assert all(32 <= ord(c) <= 126 for c in source)
    statements = ast.parse(source).body
    assert len(statements) == 1 and isinstance(statements[0], ast.Expr)
    call = statements[0].value
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords and len(call.args) == 1
    query = call.args[0]
    assert isinstance(query, ast.GeneratorExp) and 1 <= len(query.generators) <= 8
    names, variables, tables = set(), set(), set()

    def declare(node):
        assert isinstance(node, ast.Name)
        name = node.id
        assert name[0].isalpha() and name.isascii() and not keyword.iskeyword(name)
        assert name not in names and name not in vars(builtins)
        names.add(name)
        return name

    def number(node, limit):
        assert isinstance(node, ast.Constant) and type(node.value) is int
        assert 0 <= node.value <= limit
        assert ast.get_source_segment(source, node) == str(node.value)

    def field(node):
        assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
        number(node.slice, 3)
        return node.value.id

    for clause in query.generators:
        assert not clause.is_async and len(clause.ifs) <= int(bool(variables))
        name = declare(clause.target)
        tables.add(declare(clause.iter))
        if clause.ifs:
            cond = clause.ifs[0]
            assert isinstance(cond, ast.Compare) and len(cond.ops) == 1
            assert type(cond.ops[0]) in COMPARE
            a, b = field(cond.left), field(cond.comparators[0])
            assert (a == name and b in variables) or (b == name and a in variables)
        variables.add(name)

    def shape(node):
        if isinstance(node, ast.Subscript):
            assert field(node) in variables
        elif isinstance(node, ast.Constant):
            number(node, 1000000)
        elif isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            number(node.operand, 1000000)
            assert ast.get_source_segment(source, node) == "-" + str(node.operand.value)
        else:
            assert isinstance(node, ast.BinOp) and type(node.op) in ARITH
            n, d, a = shape(node.left)
            m, h, b = shape(node.right)
            return n + m + 1, max(d, h) + 1, a * b if isinstance(node.op, ast.Mult) else a + b
        return 1, 1, 1

    nodes, depth, terms = shape(query.elt)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    assert type(data) is dict and set(data) == tables
    for rows in data.values():
        assert type(rows) is tuple and len(rows) <= 256
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    return query


def enumerate_sum(query, data):
    env = {}
    visits = total = peak = 0

    def value(node):
        if isinstance(node, ast.Subscript):
            return env[node.value.id][node.slice.value]
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            return -node.operand.value
        return ARITH[type(node.op)](value(node.left), value(node.right))

    def walk(i):
        nonlocal visits, total, peak
        if i == len(query.generators):
            total += value(query.elt)
            peak = max(peak, abs(total))
            return
        clause = query.generators[i]
        rows = data[clause.iter.id]
        visits += len(rows)
        assert visits < 100000
        for row in rows:
            env[clause.target.id] = row
            if clause.ifs:
                condition = clause.ifs[0]
                relation = COMPARE[type(condition.ops[0])]
                if not relation(value(condition.left), value(condition.comparators[0])):
                    continue
            walk(i + 1)

    walk(0)
    return total, peak


def main():
    records = cases()
    assert len(records) == 8 and records == cases()
    labels, sources, answers = set(), set(), set()
    reversals = 0
    limit = 2**63
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, source, data, expected = record
        assert type(label) is str and label.isascii() and label.isprintable()
        assert 0 < len(label) <= 32 and label not in labels and source not in sources
        labels.add(label)
        sources.add(source)
        total, peak = enumerate_sum(validate(source, data), data)
        assert type(expected) is int and total == expected, (label, total, expected)
        answers.add(total)
        if -limit <= total < limit and peak >= 2**64:
            reversals += 1
    assert reversals >= 3
    assert {-limit - 1, -limit, limit - 1, limit} <= answers
    assert min(answers) < -(2**128)


if __name__ == "__main__":
    main()
