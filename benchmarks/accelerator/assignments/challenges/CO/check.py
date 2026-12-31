"""Validate the fixed examples by walking arithmetic nodes on integer inputs."""

import ast
import builtins
import keyword
from pathlib import Path
from random import Random
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def inspect_block(source, names):
    assert type(source) is str and 1 <= len(source) <= 1024
    lines = source.split("\n")
    assert 1 <= len(lines) <= 12
    assert all(line and line == line.strip() for line in lines)
    assert re.fullmatch(r"[A-Za-z0-9_ (),+*=\n-]+", source)
    assert type(names) is tuple and 2 <= len(names) <= 10
    assert len(set(names)) == len(names)
    for name in names:
        assert type(name) is str and re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*", name)
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)

    tree = ast.parse(source)
    assert len(tree.body) == len(lines) and len(list(ast.walk(tree))) <= 200
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant):
            assert type(node.value) is int and 0 <= node.value <= 1_000_000
            assert ast.get_source_segment(source, node) == str(node.value)
    block = []
    for stmt, line in zip(tree.body, lines):
        assert stmt.lineno == stmt.end_lineno
        op = None
        if isinstance(stmt, ast.Assign):
            assert len(stmt.targets) == 1
            target = stmt.targets[0]
        else:
            assert isinstance(stmt, ast.AugAssign)
            target, op = stmt.target, stmt.op
        if isinstance(target, ast.Tuple):
            assert op is None and isinstance(stmt.value, ast.Tuple)
            assert 2 <= len(target.elts) <= 10
            left, right = line.split("=")
            assert not left.strip().endswith(",") and not right.strip().endswith(",")
            assert not left.startswith("(") and not right.strip().startswith("(")
            targets, expressions = target.elts, stmt.value.elts
        else:
            targets, expressions = [target], [stmt.value]
        assert len(targets) == len(expressions)
        assert all(isinstance(t, ast.Name) and t.id in names for t in targets)
        keys = tuple(t.id for t in targets)
        assert len(set(keys)) == len(keys)
        assert all(len(list(ast.walk(expr))) <= 48 for expr in expressions)
        block.append((keys, op, expressions))
    return block


def arithmetic(op, a, b, has_constant):
    if isinstance(op, ast.Add):
        return a + b
    if isinstance(op, ast.Sub):
        return a - b
    assert isinstance(op, ast.Mult) and has_constant
    return a * b


def numeric(node, state, depth=1):
    """Return the integer value and whether the expression contains no names."""
    assert depth <= 16
    if isinstance(node, ast.Constant):
        return node.value, True
    if isinstance(node, ast.Name):
        assert node.id in state
        return state[node.id], False
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        value, _ = numeric(node.operand, state, depth + 1)
        return -value, True
    assert isinstance(node, ast.BinOp)
    a, fixed_a = numeric(node.left, state, depth + 1)
    b, fixed_b = numeric(node.right, state, depth + 1)
    return arithmetic(node.op, a, b, fixed_a or fixed_b), fixed_a and fixed_b


def trace(block, names, values):
    state = dict(zip(names, values))
    history = []
    for keys, op, expressions in block:
        pending = {}
        for key, expr in zip(keys, expressions):
            value, fixed = numeric(expr, state)
            if op is not None:
                value = arithmetic(op, state[key], value, fixed)
            pending[key] = value
        state.update(pending)
        history.append(tuple(state[key] for key in names))
    return history


def check(label, source, names, expected):
    block = inspect_block(source, names)
    d = len(names)
    assert type(expected) is tuple and len(expected) == d
    for row in expected:
        assert type(row) is tuple and len(row) == d + 1
        assert all(type(entry) is int for entry in row)

    # Reconstruct the coefficients of every prefix purely from point values.
    offsets = trace(block, names, (0,) * d)
    basis = [trace(block, names, tuple(int(j == i) for j in range(d)))
             for i in range(d)]
    for line, constants in enumerate(offsets):
        rows = tuple(
            tuple(column[line][j] - bias for column in basis) + (bias,)
            for j, bias in enumerate(constants)
        )
        assert all(abs(v) <= 1_000_000 for row in rows for v in row), (label, line)
    assert rows == expected, (label, rows, expected)

    rng = Random(54 + d)
    for k in range(32):
        # The first two coordinates distinguish all 32 signed probes.
        point = (k % 8 - 4, k // 8 - 2) + tuple(rng.randint(-9, 9) for _ in range(d - 2))
        actual = trace(block, names, point)[-1]
        predicted = tuple(
            row[-1] + sum(a * b for a, b in zip(row[:-1], point)) for row in expected
        )
        assert actual == predicted, (label, point, actual, predicted)


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    labels = set()
    for item in data:
        assert type(item) is tuple and len(item) == 4
        label = item[0]
        assert type(label) is str and re.fullmatch("[a-z]{1,40}", label)
        assert label not in labels
        labels.add(label)
        check(*item)
    print("Validated eight blocks on zero, every basis vector and 32 signed inputs each.")


if __name__ == "__main__":
    main()
