"""Recover the exact syntax of each example without running any range."""

import ast
import keyword
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def identifier(name):
    assert type(name) is str and name.isascii() and name[0].isalpha()
    assert name.isidentifier() and not keyword.iskeyword(name)
    assert name not in ("sum", "range")


def reference(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 800 and type(params) is dict
    for key, value in params.items():
        identifier(key)
        assert type(value) is int
    text = source.strip()
    call = ast.parse(text, mode="eval").body
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and len(call.args) == 1 and not call.keywords
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 5
    names, rows, used = [], [], set()

    def decimal(node):
        assert isinstance(node, ast.Constant) and type(node.value) is int
        assert text[node.col_offset:node.end_col_offset] == str(node.value)
        return node.value

    def terms(node):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            yield from terms(node.left)
            yield from terms(node.right)
        elif isinstance(node, ast.BinOp):
            assert isinstance(node.op, ast.Mult) and isinstance(node.right, ast.Name)
            amount = decimal(node.left)
            assert amount > 0
            yield names.index(node.right.id) + 1, amount
        elif isinstance(node, ast.Constant):
            yield 0, decimal(node)
        else:
            assert isinstance(node, ast.Name)
            if node.id in params:
                used.add(node.id)
                yield 0, params[node.id]
            else:
                yield names.index(node.id) + 1, 1

    for loop in gen.generators:
        assert not loop.ifs and not loop.is_async and isinstance(loop.target, ast.Name)
        key = loop.target.id
        identifier(key)
        assert key not in names and key not in params
        stop = loop.iter
        assert isinstance(stop, ast.Call) and stop.func.id == "range"
        assert len(stop.args) == 1 and not stop.keywords
        spelling = text[stop.col_offset:stop.end_col_offset]
        assert spelling.count("(") == spelling.count(")") == 1
        entries = tuple(terms(stop.args[0]))
        row = tuple(sum(k for slot, k in entries if slot == col)
                    for col in range(len(names) + 1))
        assert 0 <= row[0] <= 10**15 and all(0 <= k <= 8 for k in row[1:])
        rows.append(row)
        names.append(key)

    def body(node):
        if isinstance(node, ast.Name):
            if node.id in params:
                used.add(node.id)
                assert abs(params[node.id]) <= 1000000
                return params[node.id], 1, 1, 0
            return ("var", names.index(node.id)), 1, 1, 1
        if isinstance(node, ast.Constant):
            value = decimal(node)
            assert value <= 1000000
            return value, 1, 1, 0
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            value = decimal(node.operand)
            assert value <= 1000000 and node.operand.col_offset == node.col_offset + 1
            return -value, 1, 1, 0
        assert isinstance(node, ast.BinOp)
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        left, a, b, c = body(node.left)
        right, x, y, z = body(node.right)
        degree = c + z if op == "*" else max(c, z)
        return (op, left, right), 1 + a + x, 1 + max(b, y), degree

    expression, count, height, degree = body(gen.elt)
    assert count <= 63 and height <= 24 and degree + len(names) <= 10
    assert used == params.keys()
    return tuple(rows), expression


def same_types(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        for x, y in zip(actual, expected, strict=True):
            same_types(x, y)


if __name__ == "__main__":
    samples = cases()
    assert type(samples) is tuple and len(samples) == 8
    labels, depths = set(), set()
    large = 0
    for sample in samples:
        assert type(sample) is tuple and len(sample) == 4
        label, source, params, expected = sample
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        actual = reference(source, params)
        assert actual == expected, (label, actual, expected)
        same_types(actual, expected)
        depths.add(len(actual[0]))
        large += int(any(row[0] == 10**15 for row in actual[0]))
    assert depths == {1, 2, 3, 4, 5} and large >= 3
    print("Passed eight restricted syntax and representation checks.")
