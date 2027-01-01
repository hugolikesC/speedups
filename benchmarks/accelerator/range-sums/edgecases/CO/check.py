"""Verify fixed cases by inspecting syntax without executing the sums."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def collect_bound(node, row, indices, params, used):
    if isinstance(node, ast.BinOp):
        if isinstance(node.op, ast.Add):
            collect_bound(node.left, row, indices, params, used)
            collect_bound(node.right, row, indices, params, used)
            return
        assert isinstance(node.op, ast.Mult)
        assert isinstance(node.left, ast.Constant) and node.left.value > 0
        assert isinstance(node.right, ast.Name) and node.right.id in indices
        row[1 + indices[node.right.id]] += node.left.value
    elif isinstance(node, ast.Constant):
        assert node.value >= 0
        row[0] += node.value
    else:
        assert isinstance(node, ast.Name)
        if node.id in indices:
            row[1 + indices[node.id]] += 1
        else:
            row[0] += params[node.id]
            used.add(node.id)


def tree(node, indices, params, used):
    """Return the syntax tree with its size, depth and degree bound."""
    if isinstance(node, ast.BinOp):
        tag = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        left, ln, lh, ld = tree(node.left, indices, params, used)
        right, rn, rh, rd = tree(node.right, indices, params, used)
        degree = ld + rd if tag == "*" else max(ld, rd)
        return (tag, left, right), ln + rn + 1, 1 + max(lh, rh), degree
    if isinstance(node, ast.Name):
        if node.id in indices:
            return ("var", indices[node.id]), 1, 1, 1
        used.add(node.id)
        value = params[node.id]
    elif isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        assert node.col_offset + 1 == node.operand.col_offset
        value = -node.operand.value
    else:
        assert isinstance(node, ast.Constant)
        value = node.value
    assert type(value) is int and abs(value) <= 1_000_000
    return value, 1, 1, 0


def reference(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 800 and "#" not in source
    assert type(params) is dict and all(type(v) is int for v in params.values())
    text = source.strip()
    statement, = ast.parse(text).body
    assert isinstance(statement, ast.Expr)
    outer = statement.value
    assert isinstance(outer, ast.Call) and outer.func.id == "sum" and not outer.keywords
    generator, = outer.args
    assert isinstance(generator, ast.GeneratorExp)
    assert 1 <= len(generator.generators) <= 5
    indices, used, rows = {}, set(), []
    for clause in generator.generators:
        assert not clause.ifs and not clause.is_async
        assert isinstance(clause.target, ast.Name)
        name = clause.target.id
        assert name[0].isalpha() and name not in ("sum", "range")
        assert name not in indices and name not in params
        call = clause.iter
        assert isinstance(call, ast.Call) and call.func.id == "range" and not call.keywords
        assert ast.get_source_segment(text, call).count("(") == 1
        stop, = call.args
        row = [0] * (len(indices) + 1)
        collect_bound(stop, row, indices, params, used)
        assert 0 <= row[0] <= 10**15 and all(0 <= c <= 8 for c in row[1:])
        rows.append(tuple(row))
        indices[name] = len(indices)
    expr, size, depth, degree = tree(generator.elt, indices, params, used)
    assert size <= 63 and depth <= 24 and degree + len(rows) <= 10
    assert used == set(params)
    return (tuple(rows), expr), size, depth


def compare(got, expected):
    assert type(got) is type(expected)
    if type(got) is tuple:
        for a, b in zip(got, expected, strict=True):
            compare(a, b)
    else:
        assert got == expected, (got, expected)


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    labels, sizes, depths, loops = set(), set(), set(), set()
    for item in data:
        assert type(item) is tuple and len(item) == 4
        label, source, params, expected = item
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        result, size, depth = reference(source, params)
        compare(result, expected)
        sizes.add(size)
        depths.add(depth)
        loops.add(len(result[0]))
    assert 63 in sizes and 24 in depths and loops == {1, 2, 3, 4, 5}
    print("Verified all eight expression and bound structures.")


if __name__ == "__main__":
    main()
