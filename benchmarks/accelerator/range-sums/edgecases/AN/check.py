"""Derive rows and trees from syntax alone, without running any source."""

import ast
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def argument(call, name):
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == name and len(call.args) == 1 and not call.keywords
    return call.args[0]


def reference(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 800 and type(params) is dict
    assert all(type(key) is str and type(v) is int for key, v in params.items())
    text = source.strip()
    body = argument(ast.parse(text, mode="eval").body, "sum")
    assert isinstance(body, ast.GeneratorExp) and 1 <= len(body.generators) <= 5
    indices = []
    used = set()
    bounds = []

    def coefficients(node):
        if isinstance(node, ast.BinOp):
            if isinstance(node.op, ast.Add):
                return tuple(x + y for x, y in zip(coefficients(node.left), coefficients(node.right)))
            assert isinstance(node.op, ast.Mult)
            assert isinstance(node.left, ast.Constant) and node.left.value > 0
            assert isinstance(node.right, ast.Name) and node.right.id in indices
            return tuple(node.left.value * x for x in coefficients(node.right))
        if isinstance(node, ast.Constant):
            assert type(node.value) is int and node.value >= 0
            return (node.value,) + (0,) * len(indices)
        assert isinstance(node, ast.Name)
        if node.id in indices:
            return (0,) + tuple(int(name == node.id) for name in indices)
        used.add(node.id)
        return (params[node.id],) + (0,) * len(indices)

    for clause in body.generators:
        assert not clause.ifs and not clause.is_async and isinstance(clause.target, ast.Name)
        name = clause.target.id
        assert name not in indices and name not in params and name not in ("sum", "range")
        assert name[0].isalpha()
        stop = argument(clause.iter, "range")
        segment = ast.get_source_segment(text, clause.iter)
        assert segment.count("(") == segment.count(")") == 1
        row = coefficients(stop)
        assert 0 <= row[0] <= 10**15 and all(0 <= x <= 8 for x in row[1:])
        bounds.append(row)
        indices.append(name)

    def expression(node):
        if isinstance(node, ast.Name):
            if node.id in indices:
                return ("var", indices.index(node.id)), 1, 1, 1
            used.add(node.id)
            assert abs(params[node.id]) <= 1_000_000
            return params[node.id], 1, 1, 0
        if isinstance(node, ast.Constant):
            assert type(node.value) is int and 0 <= node.value <= 1_000_000
            return node.value, 1, 1, 0
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            assert node.operand.col_offset == node.col_offset + 1
            value = expression(node.operand)[0]
            return -value, 2, 2, 0
        assert isinstance(node, ast.BinOp)
        symbol = {ast.Add: "+", ast.Mult: "*", ast.Sub: "-"}[type(node.op)]
        left, lc, lh, ld = expression(node.left)
        right, rc, rh, rd = expression(node.right)
        degree = ld + rd if symbol == "*" else max(ld, rd)
        return (symbol, left, right), lc + rc + 1, max(lh, rh) + 1, degree

    tree, count, depth, degree = expression(body.elt)
    assert count <= 63 and depth <= 24 and degree + len(indices) <= 10
    assert used == params.keys()
    return tuple(bounds), tree


def identical(given, derived):
    assert type(given) is type(derived)
    if type(derived) is tuple:
        assert len(given) == len(derived)
        for item, expected in zip(given, derived):
            identical(item, expected)
    else:
        assert given == derived, (given, derived)


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    labels = set()
    for record in examples:
        assert type(record) is tuple and len(record) == 4
        label, source, params, expected = record
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        identical(expected, reference(source, params))


if __name__ == "__main__":
    main()
