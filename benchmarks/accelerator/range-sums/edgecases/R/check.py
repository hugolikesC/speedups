"""Use restricted syntax trees to check the fixtures without running a sum."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def collect(node, params, indices, row):
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and node.value >= 0
        row[0] += node.value
    elif isinstance(node, ast.Name):
        if node.id in params:
            row[0] += params[node.id]
        else:
            row[1 + indices.index(node.id)] += 1
    elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        collect(node.left, params, indices, row)
        collect(node.right, params, indices, row)
    else:
        assert isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult)
        assert isinstance(node.left, ast.Constant) and isinstance(node.right, ast.Name)
        assert type(node.left.value) is int and node.left.value > 0
        row[1 + indices.index(node.right.id)] += node.left.value


def expression(node, params, indices, depth=1):
    assert depth <= 24
    if isinstance(node, ast.Name) and node.id in indices:
        return ("var", indices.index(node.id)), 1
    if isinstance(node, ast.BinOp):
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        lhs, dl = expression(node.left, params, indices, depth + 1)
        rhs, dr = expression(node.right, params, indices, depth + 1)
        degree = dl + dr if op == "*" else max(dl, dr)
        return (op, lhs, rhs), degree
    if isinstance(node, ast.Name):
        value = params[node.id]
    elif isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        value = -node.operand.value
    else:
        assert isinstance(node, ast.Constant)
        value = node.value
    assert type(value) is int and abs(value) <= 1_000_000
    return value, 0


def reference(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 800
    assert type(params) is dict and all(type(v) is int for v in params.values())
    root = ast.parse(source.strip(), mode="eval").body
    assert isinstance(root, ast.Call) and root.func.id == "sum" and not root.keywords
    gen, = root.args
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 5
    assert source.count(" for ") == source.count(" in ") == len(gen.generators)
    indices, bounds = [], []
    for clause in gen.generators:
        assert not clause.ifs and not clause.is_async
        name = clause.target.id
        assert name[0].isalpha() and name not in indices and name not in params
        assert name not in ("sum", "range")
        assert clause.iter.func.id == "range" and not clause.iter.keywords
        stop, = clause.iter.args
        row = [0] * (len(indices) + 1)
        collect(stop, params, indices, row)
        assert 0 <= row[0] <= 10**15 and all(0 <= n <= 8 for n in row[1:])
        bounds.append(tuple(row))
        indices.append(name)
    used = {node.id for node in ast.walk(gen) if isinstance(node, ast.Name)}
    assert used - set(indices) - {"range"} == set(params)
    assert sum(1 for _ in ast.walk(gen.elt)) <= 63
    tree, degree = expression(gen.elt, params, indices)
    assert degree + len(bounds) <= 10
    return tuple(bounds), tree


def check_types(value):
    if type(value) is tuple:
        for child in value:
            check_types(child)
    else:
        assert type(value) in (int, str)


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    assert all(type(item) is tuple and len(item) == 4 for item in examples)
    assert len({item[0] for item in examples}) == 8
    for label, source, params, expected in examples:
        assert label.isascii() and label.isalpha() and label.islower()
        check_types(expected)
        actual = reference(source, params)
        assert actual == expected, (label, actual, expected)
    print("Eight syntax trees and all affine bounds agree.")


if __name__ == "__main__":
    main()
