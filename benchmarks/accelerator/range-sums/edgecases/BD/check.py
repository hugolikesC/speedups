"""Check the fixed cases by reading syntax only. No iteration over input ranges."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def reference(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 800 and "#" not in source
    assert type(params) is dict and all(type(v) is int for v in params.values())
    text = source.strip()
    call = ast.parse(text, mode="eval").body
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    body, = call.args
    assert isinstance(body, ast.GeneratorExp) and 1 <= len(body.generators) <= 5
    positions = {}
    used = set()
    bounds = []

    def parameter(name):
        used.add(name)
        return params[name]

    def add_term(node, row):
        if isinstance(node, ast.Constant):
            assert type(node.value) is int and node.value >= 0
            row[0] += node.value
        elif isinstance(node, ast.Name):
            if node.id in positions:
                row[positions[node.id] + 1] += 1
            else:
                row[0] += parameter(node.id)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            add_term(node.left, row)
            add_term(node.right, row)
        else:
            assert isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult)
            assert isinstance(node.left, ast.Constant) and isinstance(node.right, ast.Name)
            assert type(node.left.value) is int and node.left.value > 0
            row[positions[node.right.id] + 1] += node.left.value

    for i, loop in enumerate(body.generators):
        name = loop.target.id
        assert name[0].isalpha() and name not in positions and name not in params
        assert name not in ("sum", "range") and not loop.ifs and not loop.is_async
        assert isinstance(loop.iter, ast.Call) and loop.iter.func.id == "range"
        assert not loop.iter.keywords and ast.get_source_segment(text, loop.iter).count("(") == 1
        stop, = loop.iter.args
        row = [0] * (i + 1)
        add_term(stop, row)
        assert 0 <= row[0] <= 10**15 and all(0 <= v <= 8 for v in row[1:])
        bounds.append(tuple(row))
        positions[name] = i

    def visit(node):
        if isinstance(node, ast.BinOp):
            op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
            left, a, n, h = visit(node.left)
            right, b, m, k = visit(node.right)
            degree = a + b if op == "*" else max(a, b)
            return (op, left, right), degree, n + m + 1, 1 + max(h, k)
        if isinstance(node, ast.Name) and node.id in positions:
            return ("var", positions[node.id]), 1, 1, 1
        if isinstance(node, ast.Name):
            value = parameter(node.id)
        elif isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            assert node.col_offset + 1 == node.operand.col_offset
            value = -node.operand.value
        else:
            assert isinstance(node, ast.Constant)
            value = node.value
        assert type(value) is int and abs(value) <= 1000000
        return value, 0, 1, 1

    expr, degree, count, depth = visit(body.elt)
    assert degree + len(bounds) <= 10 and count <= 63 and depth <= 24
    assert used == params.keys()
    return tuple(bounds), expr


def compare(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            compare(a, b)
    else:
        assert type(actual) in (str, int) and actual == expected


def check():
    entries = cases()
    assert type(entries) is tuple and len(entries) == 8
    assert len({entry[0] for entry in entries}) == 8
    for entry in entries:
        assert type(entry) is tuple and len(entry) == 4
        label, source, params, expected = entry
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        compare(reference(source, params), expected)
    print("All eight bounds and expression trees match exactly")


if __name__ == "__main__":
    check()
