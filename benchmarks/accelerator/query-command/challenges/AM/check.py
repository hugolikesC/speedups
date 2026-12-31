"""Validate the declared chain and interpret its syntax on physical rows."""

import ast
import builtins
import keyword
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def validate(source, data):
    assert type(source) is str and len(source) <= 800
    assert source.isascii() and source.isprintable()
    statement, = ast.parse(source).body
    assert type(statement) is ast.Expr
    call = statement.value
    assert type(call) is ast.Call and not call.keywords
    assert type(call.func) is ast.Name and call.func.id == 'sum'
    gen, = call.args
    assert type(gen) is ast.GeneratorExp and len(gen.generators) == 8
    names, variables, tables = set(), [], []
    assert type(data) is dict

    def field(node):
        assert type(node) is ast.Subscript and type(node.value) is ast.Name
        assert node.value.id in variables and type(node.slice) is ast.Constant
        index = node.slice.value
        assert type(index) is int and 0 <= index <= 3
        assert ast.get_source_segment(source, node.slice) == str(index)
        return node.value.id, index

    for i, clause in enumerate(gen.generators):
        assert not clause.is_async
        for symbol in (clause.target, clause.iter):
            assert type(symbol) is ast.Name
            name = symbol.id
            assert name.isidentifier() and name[0].isalpha()
            assert not keyword.iskeyword(name) and name not in vars(builtins)
            assert name not in names
            names.add(name)
        variables.append(clause.target.id)
        tables.append(clause.iter.id)
        if i == 0:
            assert not clause.ifs
        else:
            test, = clause.ifs
            assert type(test) is ast.Compare
            comparison, = test.ops
            other, = test.comparators
            assert type(comparison) is (ast.Lt if i == 7 else ast.Eq)
            assert field(test.left) == (variables[i], 0)
            assert field(other) == (variables[i-1], 1)
    assert set(data) == set(tables)
    for rows in data.values():
        assert type(rows) is tuple and len(rows) <= 256
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)

    def shape(node):
        if type(node) is ast.Subscript:
            name, _ = field(node)
            return 1, 1, 1, {name}
        assert type(node) is ast.BinOp and type(node.op) in (ast.Mult, ast.Sub)
        a, h, p, u = shape(node.left)
        b, k, q, v = shape(node.right)
        return a+b+1, max(h, k)+1, p*q if type(node.op) is ast.Mult else p+q, u | v

    size, depth, terms, used = shape(gen.elt)
    assert size <= 95 and depth <= 32 and terms == 64 and used == set(variables)
    return gen


def enumerate_paths(gen, data):
    binding = {}
    visits = 0
    largest = 0

    def read(node):
        nonlocal visits, largest
        visits += 1
        if type(node) is ast.Subscript:
            return binding[node.value.id][node.slice.value]
        a, b = read(node.left), read(node.right)
        value = a * b if type(node.op) is ast.Mult else a - b
        largest = max(largest, abs(value))
        return value

    def walk(i):
        nonlocal visits
        if i == len(gen.generators):
            return read(gen.elt)
        clause = gen.generators[i]
        total = 0
        for row in data[clause.iter.id]:
            visits += 1
            if visits >= 100000:
                raise AssertionError("case exceeds visit budget")
            binding[clause.target.id] = row
            if clause.ifs:
                test = clause.ifs[0]
                a, b = read(test.left), read(test.comparators[0])
                if type(test.ops[0]) is ast.Eq:
                    if a != b:
                        continue
                elif not a < b:
                    continue
            total += walk(i+1)
        return total

    answer = walk(0)
    assert visits < 100000
    return answer, largest


def main():
    examples = cases()
    assert len(examples) == 8 and examples == cases()
    seen = set()
    results = set()
    narrow_with_large_values = 0
    for i, example in enumerate(examples):
        assert type(example) is tuple and len(example) == 4
        label, source, data, expected = example
        assert type(label) is str and 0 < len(label) <= 32
        assert label.isprintable() and label.isascii() and label not in seen
        seen.add(label)
        assert all(data != prior[2] for prior in examples[:i])
        assert type(expected) is int
        gen = validate(source, data)
        actual, largest = enumerate_paths(gen, data)
        assert actual == expected, (label, actual, expected)
        results.add(actual)
        if abs(actual) < 2**63 and largest > 2**63:
            narrow_with_large_values += 1
    assert {-2**63, 2**63-1, 2**63, 0} <= results and min(results) < -2**63
    assert narrow_with_large_values >= 2


if __name__ == '__main__':
    main()
