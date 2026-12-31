"""Check the fixed examples by walking arithmetic syntax over plain integers."""

import ast
import builtins
import keyword
from pathlib import Path
import random
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


LIMIT = 1_000_000
OPS = (ast.Add, ast.Sub, ast.Mult)


def validate_expr(node, names, depth=1):
    """Check the allowed syntax and report whether a variable is present."""
    assert depth <= 16
    if isinstance(node, ast.Name):
        assert node.id in names
        return True
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= LIMIT
        return False
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return validate_expr(node.operand, names, depth + 1)
    assert isinstance(node, ast.BinOp) and isinstance(node.op, OPS)
    left = validate_expr(node.left, names, depth + 1)
    right = validate_expr(node.right, names, depth + 1)
    assert not (isinstance(node.op, ast.Mult) and left and right)
    return left or right


def read_lines(source, names):
    assert type(source) is str and 1 <= len(source) <= 1024
    assert re.fullmatch(r"[a-zA-Z0-9_ (),+*=\n-]+", source)
    lines = source.split("\n")
    assert 1 <= len(lines) <= 12 and all(s and s == s.strip() for s in lines)
    tree = ast.parse(source)
    assert len(tree.body) == len(lines)
    assert sum(1 for _ in ast.walk(tree)) <= 200
    for statement in tree.body:
        if isinstance(statement, ast.AugAssign):
            op = statement.op
            assert isinstance(op, OPS)
            targets, exprs = [statement.target], [statement.value]
        else:
            assert isinstance(statement, ast.Assign) and len(statement.targets) == 1
            op = None
            target, value = statement.targets[0], statement.value
            if isinstance(target, ast.Tuple):
                assert isinstance(value, ast.Tuple)
                targets, exprs = target.elts, value.elts
                assert 2 <= len(targets) == len(exprs) <= 10
            else:
                targets, exprs = [target], [value]
        assert all(isinstance(t, ast.Name) and t.id in names for t in targets)
        keys = tuple(t.id for t in targets)
        assert len(set(keys)) == len(keys)
        for expr in exprs:
            assert sum(1 for _ in ast.walk(expr)) <= 48
            variable = validate_expr(expr, names)
            assert not (isinstance(op, ast.Mult) and variable)
        yield keys, exprs, op


def arithmetic(a, op, b):
    if isinstance(op, ast.Add):
        return a + b
    if isinstance(op, ast.Sub):
        return a - b
    if isinstance(op, ast.Mult):
        return a * b
    raise ValueError("unexpected arithmetic")


def number(node, state):
    if isinstance(node, ast.Name):
        return state[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    if isinstance(node, ast.BinOp):
        return arithmetic(number(node.left, state), node.op, number(node.right, state))
    raise ValueError("unexpected expression")


def trace(lines, names, vector):
    state = dict(zip(names, vector))
    for keys, exprs, op in lines:
        # Read the entire line before committing any of its destinations.
        values = [number(expr, state) for expr in exprs]
        if op is not None:
            values[0] = arithmetic(state[keys[0]], op, values[0])
        state.update(zip(keys, values))
        yield tuple(state[name] for name in names)


def check_case(label, source, names, expected):
    assert type(names) is tuple and 2 <= len(names) <= 10
    d = len(names)
    assert len(set(names)) == d
    for name in names:
        assert type(name) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name)
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    assert type(expected) is tuple and len(expected) == d
    for row in expected:
        assert type(row) is tuple and len(row) == d + 1
        assert all(type(c) is int and abs(c) <= LIMIT for c in row)

    lines = tuple(read_lines(source, names))
    zero = (0,) * d
    basis = [tuple(int(i == j) for i in range(d)) for j in range(d)]
    offsets = tuple(trace(lines, names, zero))
    assert offsets[-1] == tuple(row[-1] for row in expected), label
    assert all(abs(c) <= LIMIT for step in offsets for c in step)
    for j, unit in enumerate(basis):
        for result, origin in zip(trace(lines, names, unit), offsets):
            column = tuple(a - b for a, b in zip(result, origin))
            assert all(abs(c) <= LIMIT for c in column), (label, j, column)
        assert column == tuple(row[j] for row in expected), (label, j, column)

    rng = random.Random(54017 + d)
    seen = {zero, *basis}
    while len(seen) < d + 1 + 32:
        vector = tuple(rng.randint(-12, 12) for _ in names)
        if vector in seen:
            continue
        seen.add(vector)
        actual = tuple(trace(lines, names, vector))[-1]
        predicted = tuple(
            row[-1] + sum(a * b for a, b in zip(row[:-1], vector))
            for row in expected
        )
        assert actual == predicted, (label, vector, actual, predicted)
    return len(seen)


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    labels = set()
    count = 0
    for case in examples:
        assert type(case) is tuple and len(case) == 4
        label = case[0]
        assert type(label) is str and re.fullmatch("[a-z]{1,40}", label)
        assert label not in labels
        labels.add(label)
        count += check_case(*case)
    print(f"{len(labels)} blocks checked on {count} vectors including zero and each basis")


if __name__ == "__main__":
    main()
