"""Read only the syntax of the eight inputs and compare complete trees."""

import ast
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 800 and type(params) is dict
    assert all(type(x) is int for x in params.values())
    source = source.strip()
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    outer = statement.value
    assert isinstance(outer, ast.Call) and outer.func.id == "sum" and not outer.keywords
    body, = outer.args
    assert isinstance(body, ast.GeneratorExp)
    assert 1 <= len(body.generators) <= 5
    assert source.count(" for ") == source.count(" in ") == len(body.generators)
    used = set()
    order = []
    bounds = []

    def decimal(node):
        assert isinstance(node, ast.Constant) and type(node.value) is int
        assert source[node.col_offset:node.end_col_offset] == str(node.value)
        return node.value

    def bound(node):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return tuple(a + b for a, b in zip(bound(node.left), bound(node.right)))
        if isinstance(node, ast.Constant):
            return (decimal(node),) + (0,) * len(order)
        if isinstance(node, ast.Name) and node.id in params:
            used.add(node.id)
            return (params[node.id],) + (0,) * len(order)
        coefficient = 1
        if isinstance(node, ast.BinOp):
            assert isinstance(node.op, ast.Mult)
            coefficient = decimal(node.left)
            assert coefficient > 0
            node = node.right
        assert isinstance(node, ast.Name) and node.id in order
        return (0,) + tuple(coefficient if name == node.id else 0 for name in order)

    for loop in body.generators:
        assert isinstance(loop.target, ast.Name) and not loop.ifs and not loop.is_async
        assert loop.target.id not in params and loop.target.id not in order
        call = loop.iter
        assert isinstance(call, ast.Call) and call.func.id == "range" and not call.keywords
        stop, = call.args
        segment = source[call.col_offset:call.end_col_offset]
        assert segment.count("(") == segment.count(")") == 1
        row = bound(stop)
        assert 0 <= row[0] <= 10**15 and all(0 <= x <= 8 for x in row[1:])
        bounds.append(row)
        order.append(loop.target.id)
    for name in (*order, *params):
        assert name.isascii() and name[0].isalpha() and name.isidentifier()
        assert name not in ("sum", "range")

    def expression(node):
        if isinstance(node, ast.Name):
            if node.id in order:
                return "var", order.index(node.id)
            used.add(node.id)
            assert abs(params[node.id]) <= 1000000
            return params[node.id]
        if isinstance(node, ast.BinOp):
            op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
            return op, expression(node.left), expression(node.right)
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            assert node.operand.col_offset == node.col_offset + 1
            value = -decimal(node.operand)
        else:
            value = decimal(node)
        assert abs(value) <= 1000000
        return value

    tree = expression(body.elt)
    assert set(params) == used
    return tuple(bounds), tree


def shape(tree):
    if type(tree) is int:
        return 1, 1, 0
    if tree[0] == "var":
        return 1, 1, 1
    op, left, right = tree
    m, a, x = shape(left)
    n, b, y = shape(right)
    return m + n + 1, max(a, b) + 1, x + y if op == "*" else max(x, y)


def compare(expected, actual):
    assert type(expected) is type(actual)
    if type(actual) is tuple:
        assert len(expected) == len(actual)
        for left, right in zip(expected, actual):
            compare(left, right)
    else:
        assert expected == actual, (expected, actual)


def check():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    assert all(type(item) is tuple and len(item) == 4 for item in data)
    assert len({item[0] for item in data}) == 8
    assert sum(min(item[2].values()) < 0 for item in data) >= 3
    for label, source, params, expected in data:
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        found = reference(source, params)
        compare(expected, found)
        count, depth, degree = shape(found[1])
        assert count <= 63 and depth <= 24 and degree + len(found[0]) <= 10
    print("All eight bounds and expression trees matched, including exact types")


if __name__ == "__main__":
    check()
