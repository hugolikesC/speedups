"""Verify structure with a restricted syntax-tree walk. Never run an input."""

import ast
import keyword
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def valid_name(key):
    return (type(key) is str and key.isascii() and key.isidentifier()
            and key[0].isalpha() and not keyword.iskeyword(key)
            and key not in ("sum", "range"))


def reference(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 800 and "#" not in source
    assert type(params) is dict
    assert all(valid_name(key) and type(value) is int for key, value in params.items())
    text = source.strip()
    statement, = ast.parse(text).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    generator, = call.args
    assert isinstance(generator, ast.GeneratorExp)
    loops = generator.generators
    assert 1 <= len(loops) <= 5
    assert source.split().count("for") == source.split().count("in") == len(loops)
    names = []
    used = set()
    rows = []

    def decimal(node):
        assert isinstance(node, ast.Constant) and type(node.value) is int
        assert str(node.value) == text[node.col_offset:node.end_col_offset]
        return node.value

    def stop(node, row):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            stop(node.left, row)
            stop(node.right, row)
        elif isinstance(node, ast.BinOp):
            assert isinstance(node.op, ast.Mult) and isinstance(node.right, ast.Name)
            weight = decimal(node.left)
            assert weight > 0 and node.right.id in names
            row[1 + names.index(node.right.id)] += weight
        elif isinstance(node, ast.Name):
            if node.id in names:
                row[1 + names.index(node.id)] += 1
            else:
                used.add(node.id)
                row[0] += params[node.id]
        else:
            row[0] += decimal(node)

    for loop in loops:
        assert not loop.ifs and not loop.is_async and isinstance(loop.target, ast.Name)
        name = loop.target.id
        assert valid_name(name) and name not in names and name not in params
        assert isinstance(loop.iter, ast.Call) and loop.iter.func.id == "range"
        assert not loop.iter.keywords
        segment = text[loop.iter.col_offset:loop.iter.end_col_offset]
        assert segment.count("(") == segment.count(")") == 1
        bound, = loop.iter.args
        row = [0] * (len(names) + 1)
        stop(bound, row)
        assert 0 <= row[0] <= 10**15 and all(0 <= c <= 8 for c in row[1:])
        rows.append(tuple(row))
        names.append(name)

    size = height = 0

    def tree(node, level):
        nonlocal size, height
        size += 1
        height = max(height, level)
        if isinstance(node, ast.BinOp):
            op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
            left, x = tree(node.left, level + 1)
            right, y = tree(node.right, level + 1)
            return (op, left, right), x + y if op == "*" else max(x, y)
        if isinstance(node, ast.Name):
            if node.id in names:
                return ("var", names.index(node.id)), 1
            used.add(node.id)
            value = params[node.id]
        elif isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            assert node.operand.col_offset == node.col_offset + 1
            size += 1
            height = max(height, level + 1)
            value = -decimal(node.operand)
        else:
            value = decimal(node)
        assert -1_000_000 <= value <= 1_000_000
        return value, 0

    expression, degree = tree(generator.elt, 1)
    assert used == set(params)
    assert size <= 63 and height <= 24 and degree + len(loops) <= 10
    return (tuple(rows), expression), (size, height, degree + len(loops))


def compare(actual, reference_value):
    assert type(actual) is type(reference_value)
    if type(actual) is tuple:
        assert len(actual) == len(reference_value)
        for a, b in zip(actual, reference_value):
            compare(a, b)
    else:
        assert actual == reference_value


def main():
    entries = cases()
    assert type(entries) is tuple and len(entries) == 8
    metrics = {}
    for entry in entries:
        assert type(entry) is tuple and len(entry) == 4
        label, source, params, expected = entry
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in metrics
        calculated, metrics[label] = reference(source, params)
        assert expected == calculated, (label, expected, calculated)
        compare(expected, calculated)
    assert metrics["fulltree"][:2] == (63, 24)
    assert metrics["degreeedge"][2] == 10
    print("All eight examples have the declared rows, tree structure and plain types")


if __name__ == "__main__":
    main()
