"""Check fixed matrices through scalar arithmetic on restricted syntax trees."""

import ast
import builtins
import keyword
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def shape(node, names, depth=1):
    """Count nodes and flag syntactic variable dependence, even after cancellation."""
    assert depth <= 16
    if isinstance(node, ast.Name):
        assert node.id in names
        return 1, True
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return 1, False
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        shape(node.operand, names, depth + 1)
        return 2, False
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    left, lhs = shape(node.left, names, depth + 1)
    right, rhs = shape(node.right, names, depth + 1)
    assert not (isinstance(node.op, ast.Mult) and lhs and rhs)
    return left + right + 1, lhs or rhs


def separators(text):
    depth = count = 0
    for char in text:
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        elif char == "," and depth == 0:
            count += 1
    return count


def read(source, names):
    assert type(source) is str and source.isascii() and len(source) <= 1024
    assert all(c.isalnum() or c in "_ (),+-*=\n" for c in source)
    lines = source.split("\n")
    statements = ast.parse(source).body
    assert 1 <= len(lines) == len(statements) <= 12
    count = 0
    result = []
    for line, statement in zip(lines, statements):
        assert line and line[0] != " " and line.count("=") == 1
        if isinstance(statement, ast.AugAssign):
            op = statement.op
            assert isinstance(op, (ast.Add, ast.Sub, ast.Mult))
            targets, values = (statement.target,), (statement.value,)
        else:
            assert isinstance(statement, ast.Assign) and len(statement.targets) == 1
            op = None
            target = statement.targets[0]
            if isinstance(target, ast.Tuple):
                assert isinstance(statement.value, ast.Tuple)
                targets, values = target.elts, statement.value.elts
                assert 2 <= len(targets) <= 10
                left, right = line.split("=")
                assert separators(left) == separators(right) == len(targets) - 1
            else:
                targets, values = (target,), (statement.value,)
        assert all(isinstance(t, ast.Name) and t.id in names for t in targets)
        keys = tuple(t.id for t in targets)
        assert len(keys) == len(set(keys)) == len(values)
        for node in values:
            size, depends = shape(node, names)
            assert size <= 48 and not (isinstance(op, ast.Mult) and depends)
            count += size
        result.append((keys, values, op))
    assert count <= 200
    return result


def arithmetic(op, x, y):
    if isinstance(op, ast.Add):
        return x + y
    if isinstance(op, ast.Sub):
        return x - y
    if isinstance(op, ast.Mult):
        return x * y
    raise ValueError("unexpected operator")


def number(node, state):
    if isinstance(node, ast.Name):
        return state[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    return arithmetic(node.op, number(node.left, state), number(node.right, state))


def trace(block, names, inputs):
    state = dict(zip(names, inputs))
    snapshots = []
    for keys, nodes, op in block:
        values = [number(node, state) for node in nodes]
        if op is not None:
            values[0] = arithmetic(op, state[keys[0]], values[0])
        state.update(zip(keys, values))
        snapshots.append(tuple(state[key] for key in names))
    return snapshots


def verify(label, source, names, expected):
    d = len(names)
    assert type(names) is tuple and 2 <= d == len(set(names)) <= 10
    for name in names:
        assert type(name) is str and name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    assert type(expected) is tuple and len(expected) == d
    for row in expected:
        assert type(row) is tuple and len(row) == d + 1
        assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    block = read(source, names)
    zero = trace(block, names, (0,) * d)
    axes = [trace(block, names, tuple(int(j == k) for j in range(d))) for k in range(d)]
    for line, offsets in enumerate(zero):
        rows = tuple(tuple(axis[line][j] - b for axis in axes) + (b,)
                     for j, b in enumerate(offsets))
        assert all(abs(v) <= 1_000_000 for row in rows for v in row), (label, line)
    assert rows == expected, (label, rows, expected)

    rng = Random(5400 + d)
    for first in range(-12, 13):
        inputs = (first,) + tuple(rng.randint(-19, 19) for _ in range(d - 1))
        actual = trace(block, names, inputs)[-1]
        forecast = tuple(row[-1] + sum(a * x for a, x in zip(row[:-1], inputs))
                         for row in expected)
        assert actual == forecast, (label, inputs, actual, forecast)


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    seen = set()
    for entry in examples:
        assert type(entry) is tuple and len(entry) == 4
        label = entry[0]
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert len(label) <= 40 and label not in seen
        seen.add(label)
        verify(*entry)
    print("Checked eight blocks on zero, every basis vector and 25 mixed vectors each")


if __name__ == "__main__":
    main()
