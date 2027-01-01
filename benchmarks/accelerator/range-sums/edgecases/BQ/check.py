"""Reconstruct the expected data from restricted syntax without running sums."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def call_argument(node, name):
    assert isinstance(node, ast.Call) and not node.keywords
    assert isinstance(node.func, ast.Name) and node.func.id == name
    arg, = node.args
    return arg


def terms(node):
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        yield from terms(node.left)
        yield from terms(node.right)
    else:
        yield node


def reference(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 800 and type(params) is dict
    assert all(type(v) is int for v in params.values())
    statement, = ast.parse(source.strip()).body
    assert isinstance(statement, ast.Expr)
    gen = call_argument(statement.value, "sum")
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 5
    indices = {}
    used = set()
    bounds = []
    for clause in gen.generators:
        assert not clause.ifs and not clause.is_async
        assert isinstance(clause.target, ast.Name)
        key = clause.target.id
        assert key[0].isalpha() and key not in ("sum", "range")
        assert key not in indices and key not in params
        row = [0] * (len(indices) + 1)
        for node in terms(call_argument(clause.iter, "range")):
            if isinstance(node, ast.Constant):
                assert type(node.value) is int and node.value >= 0
                row[0] += node.value
            elif isinstance(node, ast.Name) and node.id in params:
                used.add(node.id)
                row[0] += params[node.id]
            else:
                amount = 1
                if isinstance(node, ast.BinOp):
                    assert isinstance(node.op, ast.Mult) and isinstance(node.left, ast.Constant)
                    amount, node = node.left.value, node.right
                    assert type(amount) is int and 1 <= amount <= 8
                assert isinstance(node, ast.Name) and node.id in indices
                row[1 + indices[node.id]] += amount
        assert 0 <= row[0] <= 10**15 and all(0 <= v <= 8 for v in row[1:])
        bounds.append(tuple(row))
        indices[key] = len(indices)

    def expression(node, depth=1):
        assert depth <= 24
        if isinstance(node, ast.Name):
            if node.id in indices:
                return ("var", indices[node.id]), 1
            used.add(node.id)
            assert abs(params[node.id]) <= 1000000
            return params[node.id], 0
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            assert type(node.operand.value) is int and 0 <= node.operand.value <= 1000000
            return -node.operand.value, 0
        if isinstance(node, ast.Constant):
            assert type(node.value) is int and 0 <= node.value <= 1000000
            return node.value, 0
        assert isinstance(node, ast.BinOp)
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        left, a = expression(node.left, depth + 1)
        right, b = expression(node.right, depth + 1)
        return (op, left, right), (a + b if op == "*" else max(a, b))

    tree, degree = expression(gen.elt)
    assert used == set(params) and len(list(ast.walk(gen.elt))) <= 63
    assert degree + len(indices) <= 10
    return tuple(bounds), tree


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        for a, b in zip(actual, expected, strict=True):
            same(a, b)
    else:
        assert actual == expected


def check():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    labels = set()
    counts = set()
    boundary = 0
    for case in examples:
        assert type(case) is tuple and len(case) == 4
        label, source, params, expected = case
        assert label.isascii() and label.isalpha() and label.islower() and label not in labels
        labels.add(label)
        same(reference(source, params), expected)
        counts.add(len(expected[0]))
        boundary += any(8 in row[1:] for row in expected[0])
    assert counts == {1, 2, 3, 4, 5} and boundary >= 5
    print("Verified eight exact cases and all five loop counts")


if __name__ == "__main__":
    check()
