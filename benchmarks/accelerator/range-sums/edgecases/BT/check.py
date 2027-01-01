"""Check every fixture with a restricted syntax reader. No ranges are run."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert 0 < len(source) <= 800
    source = source.strip(" ")
    assert type(params) is dict
    assert all(type(key) is str and type(value) is int for key, value in params.items())
    used = set()
    slots = {}

    def name(node):
        assert isinstance(node, ast.Name) and node.id[0].isalpha()
        assert node.id not in ("sum", "range")
        return node.id

    def argument(call, function):
        assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
        assert call.func.id == function and len(call.args) == 1 and not call.keywords
        return call.args[0]

    def number(node):
        assert isinstance(node, ast.Constant) and type(node.value) is int
        assert source[node.col_offset:node.end_col_offset] == str(node.value)
        return node.value

    def parameter(key):
        used.add(key)
        return params[key]

    def terms(node):
        if isinstance(node, ast.BinOp):
            if isinstance(node.op, ast.Add):
                yield from terms(node.left)
                yield from terms(node.right)
            else:
                assert isinstance(node.op, ast.Mult)
                factor = number(node.left)
                assert 1 <= factor <= 8
                yield slots[name(node.right)] + 1, factor
        elif isinstance(node, ast.Name):
            key = name(node)
            if key in slots:
                yield slots[key] + 1, 1
            else:
                yield 0, parameter(key)
        else:
            yield 0, number(node)

    def expression(node):
        if isinstance(node, ast.BinOp):
            op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
            return op, expression(node.left), expression(node.right)
        if isinstance(node, ast.Name):
            key = name(node)
            if key in slots:
                return "var", slots[key]
            value = parameter(key)
        elif isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            assert node.operand.col_offset == node.col_offset + 1
            value = -number(node.operand)
        else:
            value = number(node)
        assert abs(value) <= 1000000
        return value

    query = argument(ast.parse(source, mode="eval").body, "sum")
    assert isinstance(query, ast.GeneratorExp)
    size = len(query.generators)
    assert 1 <= size <= 5
    assert source.count(" for ") == source.count(" in ") == size
    bounds = []
    for i, loop in enumerate(query.generators):
        assert not loop.ifs and not loop.is_async
        key = name(loop.target)
        assert key not in params and key not in slots
        stop = argument(loop.iter, "range")
        segment = source[loop.iter.col_offset:loop.iter.end_col_offset]
        assert segment.count("(") == segment.count(")") == 1
        row = [0] * (i + 1)
        for column, amount in terms(stop):
            row[column] += amount
        assert 0 <= row[0] <= 10**15 and all(0 <= n <= 8 for n in row[1:])
        bounds.append(tuple(row))
        slots[key] = i
    tree = expression(query.elt)
    assert used == set(params)
    return tuple(bounds), tree


def shape(tree):
    if type(tree) is int:
        return 1, 1, 0
    assert type(tree) is tuple and type(tree[0]) is str
    if tree[0] == "var":
        assert len(tree) == 2 and type(tree[1]) is int
        return 1, 1, 1
    op, left, right = tree
    assert op in ("+", "-", "*")
    nl, hl, dl = shape(left)
    nr, hr, dr = shape(right)
    return nl + nr + 1, max(hl, hr) + 1, dl + dr if op == "*" else max(dl, dr)


def check():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8 and examples == cases()
    labels = set()
    dimensions = []
    for item in examples:
        assert type(item) is tuple and len(item) == 4
        label, source, params, expected = item
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        assert type(expected) is tuple and expected == reference(source, params), label
        bounds, tree = expected
        assert type(bounds) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row) for row in bounds)
        dimensions.append(len(bounds))
        count, depth, degree = shape(tree)
        assert count <= 63 and depth <= 24 and degree + len(bounds) <= 10
        if label == "width":
            assert count == 63
        if label == "depth":
            assert depth == 24
        if label == "length":
            assert len(source) == 800
    assert sorted(dimensions) == [1, 2, 3, 4, 5, 5, 5, 5]


if __name__ == "__main__":
    check()
