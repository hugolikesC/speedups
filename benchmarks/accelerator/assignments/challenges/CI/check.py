"""Inspect fixed arithmetic trees and derive each line's rows from point values."""

import ast
import builtins
import keyword
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


LIMIT = 1000000


def variable(node, names, depth=1):
    assert depth <= 16
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= LIMIT
        return False
    if isinstance(node, ast.Name):
        assert node.id in names
        return True
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return variable(node.operand, names, depth + 1)
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    left = variable(node.left, names, depth + 1)
    right = variable(node.right, names, depth + 1)
    assert not (isinstance(node.op, ast.Mult) and left and right)
    return left or right


def block(source, names):
    assert type(source) is str and len(source) <= 1024
    assert re.fullmatch(r"[A-Za-z0-9_ (),+*=\n-]+", source)
    assert not re.search(r"\b0[0-9]", source)
    lines = source.split("\n")
    assert 1 <= len(lines) <= 12
    assert all(line and line == line.lstrip() and not line.endswith(",") for line in lines)
    tree = ast.parse(source)
    assert len(tree.body) == len(lines) and len(list(ast.walk(tree))) <= 200
    for stmt in tree.body:
        if isinstance(stmt, ast.AugAssign):
            assert isinstance(stmt.op, (ast.Add, ast.Sub, ast.Mult))
            targets, values = [stmt.target], [stmt.value]
        else:
            assert isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
            target = stmt.targets[0]
            if isinstance(target, ast.Tuple):
                assert isinstance(stmt.value, ast.Tuple)
                targets, values = target.elts, stmt.value.elts
                assert 2 <= len(targets) <= 10
            else:
                targets, values = [target], [stmt.value]
        assert len(targets) == len(values) == len({t.id for t in targets})
        assert all(isinstance(t, ast.Name) and t.id in names for t in targets)
        for value in values:
            assert len(list(ast.walk(value))) <= 48
            uses_name = variable(value, names)
            if isinstance(stmt, ast.AugAssign) and isinstance(stmt.op, ast.Mult):
                assert not uses_name
    return tree.body


def binary(op, a, b):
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
    return binary(node.op, number(node.left, state), number(node.right, state))


def trace(statements, names, point):
    state = dict(zip(names, point))
    history = []
    for stmt in statements:
        if isinstance(stmt, ast.AugAssign):
            key = stmt.target.id
            state[key] = binary(stmt.op, state[key], number(stmt.value, state))
        elif isinstance(stmt.targets[0], ast.Tuple):
            replacements = {target.id: number(value, state)
                            for target, value in zip(stmt.targets[0].elts, stmt.value.elts)}
            state.update(replacements)
        else:
            state[stmt.targets[0].id] = number(stmt.value, state)
        history.append(tuple(state[name] for name in names))
    return history


def check():
    entries = cases()
    assert type(entries) is tuple and len(entries) == 8 and entries == cases()
    labels = set()
    for entry in entries:
        assert type(entry) is tuple and len(entry) == 4
        label, source, names, expected = entry
        assert type(label) is str and re.fullmatch("[a-z]{1,40}", label)
        assert label not in labels
        labels.add(label)
        d = len(names)
        assert type(names) is tuple and 2 <= d <= 10 and len(set(names)) == d
        for name in names:
            assert type(name) is str and re.fullmatch("[A-Za-z][A-Za-z0-9_]*", name)
            assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
            assert name not in vars(builtins)
        assert type(expected) is tuple and len(expected) == d
        for row in expected:
            assert type(row) is tuple and len(row) == d + 1
            assert all(type(v) is int and abs(v) <= LIMIT for v in row)
        assert any(abs(v) == LIMIT for row in expected for v in row)
        statements = block(source, names)
        zero = (0,) * d
        basis = tuple(tuple(int(i == j) for j in range(d)) for i in range(d))
        columns = [trace(statements, names, point) for point in (zero,) + basis]
        for line, (offset, *units) in enumerate(zip(*columns)):
            rows = tuple(tuple(unit[i] - c for unit in units) + (c,)
                         for i, c in enumerate(offset))
            assert all(abs(v) <= LIMIT for row in rows for v in row), (label, line)
        assert rows == expected, (label, rows)
        points = {tuple((t * (2*j + 1) + j*j + 13*j) % 29 - 14 for j in range(d))
                  for t in range(29)}
        points.difference_update((zero,) + basis)
        assert len(points) >= 20
        for point in points:
            predicted = tuple(sum(a*x for a, x in zip(row, point + (1,))) for row in expected)
            assert trace(statements, names, point)[-1] == predicted, (label, point)


if __name__ == "__main__":
    check()
