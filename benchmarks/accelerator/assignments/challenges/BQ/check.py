"""Verify the fixed blocks by reading their syntax and doing scalar arithmetic."""

import ast
import builtins
import keyword
from pathlib import Path
from random import Random
from string import ascii_letters, digits
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def has_variable(node, names, depth=1):
    assert depth <= 16
    if isinstance(node, ast.Name):
        assert node.id in names
        return True
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return False
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return has_variable(node.operand, names, depth + 1)
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    left = has_variable(node.left, names, depth + 1)
    right = has_variable(node.right, names, depth + 1)
    assert not (isinstance(node.op, ast.Mult) and left and right)
    return left or right


def combine(op, a, b):
    if isinstance(op, ast.Add):
        return a + b
    if isinstance(op, ast.Sub):
        return a - b
    assert isinstance(op, ast.Mult)
    return a * b


def number(node, state):
    if isinstance(node, ast.Name):
        return state[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    return combine(node.op, number(node.left, state), number(node.right, state))


def check_line(line, names, states):
    op = None
    if isinstance(line, ast.AugAssign):
        targets, values, op = [line.target], [line.value], line.op
    else:
        assert isinstance(line, ast.Assign) and len(line.targets) == 1
        target = line.targets[0]
        if isinstance(target, ast.Tuple):
            assert isinstance(line.value, ast.Tuple)
            targets, values = target.elts, line.value.elts
        else:
            targets, values = [target], [line.value]
    keys = [t.id for t in targets]
    assert len(keys) == len(set(keys)) == len(values)
    assert all(key in names for key in keys)
    for expr in values:
        assert len(list(ast.walk(expr))) <= 48
        variable = has_variable(expr, names)
        assert not (isinstance(op, ast.Mult) and variable)
    for state in states:
        numbers = [number(expr, state) for expr in values]
        if op is not None:
            numbers[0] = combine(op, state[keys[0]], numbers[0])
        state.update(zip(keys, numbers, strict=True))


def check_case(label, source, names, expected):
    assert label.isascii() and label.isalpha() and label.islower() and len(label) <= 40
    d = len(names)
    assert type(names) is tuple and 2 <= d <= 10 and len(set(names)) == d
    for name in names:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not (keyword.iskeyword(name) or keyword.issoftkeyword(name) or hasattr(builtins, name))
    assert type(expected) is tuple and len(expected) == d
    for row in expected:
        assert type(row) is tuple and len(row) == d + 1 and all(type(v) is int for v in row)
    assert len(source) <= 1024 and set(source) <= set(ascii_letters + digits + "_ (),+-*=\n")
    assert all(line and line[0].isalpha() for line in source.split("\n"))
    tree = ast.parse(source)
    assert 1 <= len(tree.body) == source.count("\n") + 1 <= 12
    assert len(list(ast.walk(tree))) <= 200

    rng = Random(985)
    vectors = [(0,) * d] + [tuple(int(i == j) for i in range(d)) for j in range(d)]
    vectors += [(k,) + tuple(rng.randint(-12, 12) for _ in range(d - 1))
                for k in range(-12, 13)]
    states = [dict(zip(names, vector)) for vector in vectors]
    for line in tree.body:
        check_line(line, names, states)
        zero = states[0]
        rows = tuple(tuple(s[key] - zero[key] for s in states[1:d+1]) + (zero[key],)
                     for key in names)
        assert all(abs(v) <= 1000000 for row in rows for v in row)
    assert rows == expected, (label, rows, expected)
    for vector, state in zip(vectors, states):
        result = tuple(row[-1] + sum(a * b for a, b in zip(row[:-1], vector))
                       for row in expected)
        assert result == tuple(state[key] for key in names), (label, vector)


if __name__ == "__main__":
    blocks = cases()
    assert type(blocks) is tuple and len(blocks) == len({b[0] for b in blocks}) == 8
    for block in blocks:
        assert type(block) is tuple and len(block) == 4
        check_case(*block)
    print("Verified eight blocks on zero, all unit vectors and 25 signed inputs each")
