"""Independently translate just the allowed syntax from Python's AST."""

import ast
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def number(node, limit):
    assert isinstance(node, ast.Constant) and type(node.value) is int
    assert 0 <= node.value <= limit
    return node.value


def collect(node, row, indices, params):
    if isinstance(node, ast.Constant):
        row[0] += number(node, 10**15)
    elif isinstance(node, ast.Name):
        if node.id in params:
            row[0] += params[node.id]
        else:
            row[1 + indices.index(node.id)] += 1
    else:
        assert isinstance(node, ast.BinOp)
        if isinstance(node.op, ast.Add):
            collect(node.left, row, indices, params)
            collect(node.right, row, indices, params)
        else:
            assert isinstance(node.op, ast.Mult) and isinstance(node.right, ast.Name)
            scale = number(node.left, 8)
            assert scale > 0
            row[1 + indices.index(node.right.id)] += scale


def expr(node, indices, params, depth=1):
    assert depth <= 24
    if isinstance(node, ast.Name):
        if node.id in params:
            assert abs(params[node.id]) <= 1000000
            return params[node.id], 0
        return ("var", indices.index(node.id)), 1
    if isinstance(node, ast.Constant):
        return number(node, 1000000), 0
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        return -number(node.operand, 1000000), 0
    assert isinstance(node, ast.BinOp)
    op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
    left, a = expr(node.left, indices, params, depth + 1)
    right, b = expr(node.right, indices, params, depth + 1)
    return (op, left, right), a + b if op == "*" else max(a, b)


def reference(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 800
    assert type(params) is dict and all(type(x) is int for x in params.values())
    outer = ast.parse(source.strip(), mode="eval").body
    assert isinstance(outer, ast.Call) and outer.func.id == "sum" and not outer.keywords
    gen, = outer.args
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 5
    indices, bounds = [], []
    for clause in gen.generators:
        assert not clause.is_async and not clause.ifs
        assert isinstance(clause.target, ast.Name)
        name = clause.target.id
        assert name not in indices and name not in params
        call = clause.iter
        assert isinstance(call, ast.Call) and call.func.id == "range" and not call.keywords
        stop, = call.args
        row = [0] * (len(indices) + 1)
        collect(stop, row, indices, params)
        assert 0 <= row[0] <= 10**15 and all(0 <= k <= 8 for k in row[1:])
        bounds.append(tuple(row))
        indices.append(name)
    for name in (*indices, *params):
        assert name[0].isalpha() and name.isidentifier() and not keyword.iskeyword(name)
        assert name not in ("sum", "range")
    names = {node.id for node in ast.walk(gen) if isinstance(node, ast.Name)}
    assert names - set(indices) - {"range"} == set(params)
    assert len(list(ast.walk(gen.elt))) <= 63
    result, degree = expr(gen.elt, indices, params)
    assert degree + len(indices) <= 10
    return tuple(bounds), result


def check_types(expected, actual):
    assert type(expected) is type(actual)
    if type(actual) is tuple:
        for left, right in zip(expected, actual, strict=True):
            check_types(left, right)


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    labels = set()
    sizes = set()
    for case in data:
        assert type(case) is tuple and len(case) == 4
        label, source, params, expected = case
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        actual = reference(source, params)
        assert expected == actual, (label, expected, actual)
        check_types(expected, actual)
        sizes.add(len(actual[0]))
    assert sizes == {1, 2, 3, 4, 5}
    print("Verified eight exact reader outputs across all five loop counts")


if __name__ == "__main__":
    main()
