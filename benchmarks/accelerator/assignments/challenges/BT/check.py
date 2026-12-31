"""Verify the fixed examples with scalar arithmetic on syntax nodes."""

import ast
import builtins
import keyword
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def inspect_expr(node, source):
    # Return depth and whether this expression mentions any slot.
    if isinstance(node, ast.Name):
        return 1, True
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        assert ast.get_source_segment(source, node) == str(node.value)
        return 1, False
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        assert ast.get_source_segment(source, node) == "-" + str(node.operand.value)
        inspect_expr(node.operand, source)
        return 2, False
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, left = inspect_expr(node.left, source)
    b, right = inspect_expr(node.right, source)
    if isinstance(node.op, ast.Mult):
        assert not (left and right)
    return max(a, b) + 1, left or right


def validate(source, names):
    assert type(names) is tuple and 2 <= len(names) == len(set(names)) <= 10
    for name in names:
        assert name.isascii() and name[0].isalpha() and name.isidentifier()
        assert not keyword.iskeyword(name) and name not in vars(builtins)
        assert name not in ("match", "case", "type")
    assert source.isascii() and len(source) <= 1024
    assert all(ch.isalnum() or ch in "_ (),=+-*\n" for ch in source)
    lines = source.split("\n")
    assert 1 <= len(lines) <= 12 and all(s and s == s.lstrip() for s in lines)
    tree = ast.parse(source)
    assert len(tree.body) == len(lines) and sum(1 for _ in ast.walk(tree)) <= 200
    assert all(n.id in names for n in ast.walk(tree) if isinstance(n, ast.Name))
    for line in tree.body:
        if isinstance(line, ast.Assign):
            target, = line.targets
            if isinstance(target, ast.Tuple):
                assert isinstance(line.value, ast.Tuple)
                assert 2 <= len(target.elts) == len(line.value.elts) <= 10
                assert len({n.id for n in target.elts}) == len(target.elts)
                values = line.value.elts
            else:
                assert isinstance(target, ast.Name)
                values = [line.value]
        else:
            assert isinstance(line, ast.AugAssign) and isinstance(line.target, ast.Name)
            assert isinstance(line.op, (ast.Add, ast.Sub, ast.Mult))
            values = [line.value]
        for value in values:
            depth, variable = inspect_expr(value, source)
            assert depth <= 16 and sum(1 for _ in ast.walk(value)) <= 48
            if isinstance(line, ast.AugAssign) and isinstance(line.op, ast.Mult):
                assert not variable
    return tree.body


def combine(op, left, right):
    if isinstance(op, ast.Add):
        return left + right
    if isinstance(op, ast.Sub):
        return left - right
    assert isinstance(op, ast.Mult)
    return left * right


def scalar(node, env):
    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    return combine(node.op, scalar(node.left, env), scalar(node.right, env))


def trace(lines, names, vector):
    env = dict(zip(names, vector))
    states = []
    for line in lines:
        if isinstance(line, ast.AugAssign):
            key = line.target.id
            env[key] = combine(line.op, env[key], scalar(line.value, env))
        elif isinstance(line.targets[0], ast.Tuple):
            pending = {key.id: scalar(expr, env)
                       for key, expr in zip(line.targets[0].elts, line.value.elts)}
            env.update(pending)
        else:
            env[line.targets[0].id] = scalar(line.value, env)
        states.append(tuple(env[key] for key in names))
    return states


def check():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8
    assert len({item[0] for item in suite}) == 8
    rng = Random(5454)
    for label, source, names, expected in suite:
        assert label.isascii() and label.isalpha() and label.islower() and len(label) <= 40
        lines = validate(source, names)
        d = len(names)
        assert type(expected) is tuple and len(expected) == d
        for row in expected:
            assert type(row) is tuple and len(row) == d + 1
            assert all(type(v) is int for v in row)

        # Reconstruct every intermediate affine map from point values.
        origins = trace(lines, names, (0,) * d)
        axes = [trace(lines, names, tuple(int(i == j) for i in range(d))) for j in range(d)]
        for step, offsets in enumerate(origins):
            rows = tuple(tuple(axis[step][i] - offsets[i] for axis in axes) + (offsets[i],)
                         for i in range(d))
            assert all(abs(x) <= 1000000 for row in rows for x in row)
        assert rows == expected, (label, rows, expected)

        for first in range(-12, 13):
            vector = (first,) + tuple(rng.randint(-15, 15) for _ in range(d - 1))
            product = tuple(sum(a*b for a, b in zip(row, vector + (1,))) for row in expected)
            assert trace(lines, names, vector)[-1] == product, (label, vector)


if __name__ == "__main__":
    check()
