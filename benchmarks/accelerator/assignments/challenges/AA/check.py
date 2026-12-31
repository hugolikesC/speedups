"""Validate the fixed syntax and the predicted rows without running source."""

import ast
import builtins
import keyword
import operator
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}


def shape(node, names, source):
    if isinstance(node, ast.Name):
        assert node.id in names
        return 1, 1, True
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        assert ast.get_source_segment(source, node) == str(node.value)
        return 1, 1, False
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        assert node.operand.col_offset == node.col_offset + 1
        shape(node.operand, names, source)
        return 2, 2, False
    assert isinstance(node, ast.BinOp) and type(node.op) in OPS
    n1, h1, v1 = shape(node.left, names, source)
    n2, h2, v2 = shape(node.right, names, source)
    assert not (isinstance(node.op, ast.Mult) and v1 and v2)
    return 1 + n1 + n2, 1 + max(h1, h2), v1 or v2


def inspect_block(source, names):
    assert type(source) is str and source.isascii() and len(source) <= 1024
    assert all(ch.isalnum() or ch in "_ (),+-*=\n" for ch in source)
    lines = source.split("\n")
    assert all(line and line[0].isalpha() for line in lines)
    statements = ast.parse(source).body
    assert 1 <= len(statements) == len(lines) <= 12
    groups = []
    nodes = 0
    for stmt in statements:
        if isinstance(stmt, ast.AugAssign):
            targets, values, op = [stmt.target], [stmt.value], type(stmt.op)
            assert op in OPS
        else:
            assert isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
            target, op = stmt.targets[0], None
            if isinstance(target, ast.Tuple):
                assert isinstance(stmt.value, ast.Tuple)
                targets, values = target.elts, stmt.value.elts
                assert 2 <= len(targets) == len(values) <= 10
            else:
                targets, values = [target], [stmt.value]
        assert all(isinstance(t, ast.Name) and t.id in names for t in targets)
        keys = tuple(t.id for t in targets)
        assert len(set(keys)) == len(keys)
        for expr in values:
            count, depth, variable = shape(expr, names, source)
            assert count <= 48 and depth <= 16
            assert op is not ast.Mult or not variable
            nodes += count
        groups.append((keys, op, values))
    assert nodes <= 200
    return groups


def number(expr, values):
    if isinstance(expr, ast.Name):
        return values[expr.id]
    if isinstance(expr, ast.Constant):
        return expr.value
    if isinstance(expr, ast.UnaryOp):
        return -expr.operand.value
    return OPS[type(expr.op)](number(expr.left, values), number(expr.right, values))


def history(groups, names, vector):
    values = dict(zip(names, vector))
    snapshots = []
    for keys, op, expressions in groups:
        results = [number(expr, values) for expr in expressions]
        if op is not None:
            results[0] = OPS[op](values[keys[0]], results[0])
        values.update(zip(keys, results))
        snapshots.append(tuple(values[key] for key in names))
    return snapshots


def verify(label, source, names, expected):
    assert type(names) is tuple and 2 <= len(names) <= 10
    assert len(set(names)) == len(names)
    for name in names:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not (keyword.iskeyword(name) or keyword.issoftkeyword(name) or hasattr(builtins, name))
    d = len(names)
    assert type(expected) is tuple and len(expected) == d
    for row in expected:
        assert type(row) is tuple and len(row) == d + 1
        assert all(type(x) is int and abs(x) <= 1000000 for x in row)

    groups = inspect_block(source, names)
    zero = history(groups, names, (0,) * d)
    basis = [history(groups, names, tuple(int(j == k) for j in range(d))) for k in range(d)]
    # Recover every intermediate matrix, so an overwrite cannot hide
    # an out-of-range coefficient on an earlier line.
    for step, offsets in enumerate(zero):
        rows = tuple(tuple(col[step][i] - offset for col in basis) + (offset,)
                     for i, offset in enumerate(offsets))
        assert all(abs(x) <= 1000000 for row in rows for x in row), (label, step)
    assert rows == expected, (label, rows, expected)

    rng = Random(7103 + d)
    for first in range(-16, 16):
        vector = (first,) + tuple(rng.randint(-20, 20) for _ in range(d - 1))
        actual = history(groups, names, vector)[-1]
        predicted = tuple(row[-1] + sum(x * y for x, y in zip(row, vector)) for row in expected)
        assert actual == predicted, (label, vector)


def main():
    entries = cases()
    assert type(entries) is tuple and len(entries) == 8
    labels = set()
    for case in entries:
        assert type(case) is tuple and len(case) == 4
        label = case[0]
        assert label.isascii() and label.isalpha() and label.islower() and len(label) <= 40
        assert label not in labels
        labels.add(label)
        verify(*case)
    print("Verified eight matrices, all intermediate rows and 32 signed inputs per case.")


if __name__ == "__main__":
    main()
