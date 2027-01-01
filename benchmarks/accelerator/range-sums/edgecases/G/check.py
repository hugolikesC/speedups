"""Check the eight records by inspecting syntax, without running the sums."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def call_arg(node, name):
    assert isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    assert node.func.id == name and not node.keywords and len(node.args) == 1
    return node.args[0]


def bound(node, names, params):
    row = [0] * (len(names) + 1)

    def collect(term):
        if isinstance(term, ast.Constant):
            assert type(term.value) is int and term.value >= 0
            row[0] += term.value
        elif isinstance(term, ast.Name):
            if term.id in params:
                row[0] += params[term.id]
            else:
                row[1 + names.index(term.id)] += 1
        elif isinstance(term, ast.BinOp) and isinstance(term.op, ast.Add):
            collect(term.left)
            collect(term.right)
        else:
            assert isinstance(term, ast.BinOp) and isinstance(term.op, ast.Mult)
            assert isinstance(term.left, ast.Constant) and term.left.value > 0
            assert isinstance(term.right, ast.Name)
            row[1 + names.index(term.right.id)] += term.left.value

    collect(node)
    assert 0 <= row[0] <= 10**15 and all(0 <= v <= 8 for v in row[1:])
    return tuple(row)


def expression(node, names, params, depth=1):
    assert depth <= 24
    if isinstance(node, ast.Name):
        if node.id in params:
            assert abs(params[node.id]) <= 10**6
            return params[node.id], 0
        return ("var", names.index(node.id)), 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 10**6
        return node.value, 0
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        number, _ = expression(node.operand, names, params, depth + 1)
        return -number, 0
    assert isinstance(node, ast.BinOp)
    op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
    left, a = expression(node.left, names, params, depth + 1)
    right, b = expression(node.right, names, params, depth + 1)
    return (op, left, right), (a + b if op == "*" else max(a, b))


def reference(source, params):
    assert source.isascii() and source.isprintable() and len(source) <= 800
    module = ast.parse(source.strip())
    assert len(module.body) == 1 and isinstance(module.body[0], ast.Expr)
    gen = call_arg(module.body[0].value, "sum")
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 5
    rows, names = [], []
    for clause in gen.generators:
        assert not clause.ifs and not clause.is_async
        assert isinstance(clause.target, ast.Name)
        name = clause.target.id
        assert name not in names and name not in params
        rows.append(bound(call_arg(clause.iter, "range"), names, params))
        names.append(name)
    used = {n.id for n in ast.walk(gen) if isinstance(n, ast.Name)}
    assert used.difference(names, {"range"}) == set(params)
    assert sum(1 for _ in ast.walk(gen.elt)) <= 63
    expr, degree = expression(gen.elt, names, params)
    assert degree + len(names) <= 10
    return tuple(rows), expr


def check_types(value, expected):
    assert type(value) is type(expected)
    if type(value) is tuple:
        assert len(value) == len(expected)
        for child, ref in zip(value, expected):
            check_types(child, ref)
    else:
        assert type(value) in (int, str) and value == expected


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    labels = set()
    for record in examples:
        assert type(record) is tuple and len(record) == 4
        label, source, params, expected = record
        assert label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        assert type(params) is dict and all(type(v) is int for v in params.values())
        actual = reference(source, params)
        assert actual == expected, (label, actual, expected)
        check_types(expected, actual)
    print("All eight trees and coefficient rows match the restricted syntax reader.")


if __name__ == "__main__":
    main()
