"""Inspect the fixed source as syntax only and check the exact output shapes."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def bound(stop, indices, params):
    row = [0] * (len(indices) + 1)
    pending = [stop]
    while pending:
        term = pending.pop()
        if isinstance(term, ast.BinOp) and isinstance(term.op, ast.Add):
            pending.extend((term.left, term.right))
        elif isinstance(term, ast.Constant):
            assert type(term.value) is int and term.value >= 0
            row[0] += term.value
        elif isinstance(term, ast.Name) and term.id in params:
            row[0] += params[term.id]
        elif isinstance(term, ast.Name):
            row[indices[term.id] + 1] += 1
        else:
            assert isinstance(term, ast.BinOp) and isinstance(term.op, ast.Mult)
            assert isinstance(term.left, ast.Constant) and isinstance(term.right, ast.Name)
            assert type(term.left.value) is int and term.left.value > 0
            row[indices[term.right.id] + 1] += term.left.value
    assert 0 <= row[0] <= 10**15 and all(0 <= k <= 8 for k in row[1:])
    return tuple(row)


def arithmetic(node, indices, params):
    if isinstance(node, ast.Name):
        if node.id in indices:
            return ("var", indices[node.id]), 1
        assert abs(params[node.id]) <= 1000000
        return params[node.id], 0
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return node.value, 0
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        leaf, _ = arithmetic(node.operand, indices, params)
        return -leaf, 0
    assert isinstance(node, ast.BinOp)
    op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
    left, x = arithmetic(node.left, indices, params)
    right, y = arithmetic(node.right, indices, params)
    return (op, left, right), (x + y if op == "*" else max(x, y))


def depth(node):
    return 1 + max((depth(child) for child in ast.iter_child_nodes(node)), default=0)


def reference(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 800 and type(params) is dict
    assert all(type(v) is int for v in params.values())
    statement, = ast.parse(source.strip()).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 5
    indices, rows = {}, []
    for clause in gen.generators:
        assert not clause.ifs and not clause.is_async
        assert clause.iter.func.id == "range" and not clause.iter.keywords
        stop, = clause.iter.args
        rows.append(bound(stop, indices, params))
        name = clause.target.id
        assert name not in indices and name not in params
        indices[name] = len(indices)
    names = {n.id for n in ast.walk(gen) if isinstance(n, ast.Name)}
    assert names - set(indices) - {"range"} == set(params)
    assert all(name[0].isalpha() and name not in ("sum", "range")
               for name in (*indices, *params))
    assert len(list(ast.walk(gen.elt))) <= 63 and depth(gen.elt) <= 24
    expr, degree = arithmetic(gen.elt, indices, params)
    assert degree + len(indices) <= 10
    return tuple(rows), expr


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def left_depth(expr):
    size = 0
    while type(expr) is tuple and len(expr) == 3:
        size += 1
        expr = expr[1]
    return size


def check():
    inputs = cases()
    assert type(inputs) is tuple and len(inputs) == 8
    seen = set()
    lengths = set()
    deep = 0
    for case in inputs:
        assert type(case) is tuple and len(case) == 4
        label, source, params, expected = case
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 40 and label not in seen
        seen.add(label)
        actual = reference(source, params)
        assert exact(expected, actual), (label, expected, actual)
        lengths.add(len(actual[0]))
        deep += left_depth(actual[1]) >= 4
    assert lengths == {1, 2, 3, 4, 5} and deep >= 3
    assert inputs[0][3][0] == inputs[5][3][0]
    assert inputs[0][3][1] != inputs[5][3][1]
    print(len(inputs), "cases passed,", deep, "with four or more left reductions")


if __name__ == "__main__":
    check()
