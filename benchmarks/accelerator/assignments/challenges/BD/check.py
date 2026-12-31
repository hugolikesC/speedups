"""Use Python's syntax tree and independent scalar arithmetic on fixed inputs."""

import ast
import builtins
import keyword
from pathlib import Path
from random import Random
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def binary(op, left, right):
    if isinstance(op, ast.Add):
        return left + right
    if isinstance(op, ast.Sub):
        return left - right
    if isinstance(op, ast.Mult):
        return left * right
    raise AssertionError(type(op))


def scalar(node, values):
    if isinstance(node, ast.Name):
        return values[node.id]
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -scalar(node.operand, values)
    assert isinstance(node, ast.BinOp)
    return binary(node.op, scalar(node.left, values), scalar(node.right, values))


def constant(node):
    return not any(isinstance(part, ast.Name) for part in ast.walk(node))


def depth(node):
    return 1 + max((depth(child) for child in ast.iter_child_nodes(node)), default=0)


def check_block(source, names):
    assert type(names) is tuple and 2 <= len(names) <= 10 and len(set(names)) == len(names)
    for name in names:
        assert re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*", name)
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    assert len(source) <= 1024 and re.fullmatch(r"[a-zA-Z0-9_ (),+*=\n-]+", source)
    assert all(line and not line.startswith(" ") for line in source.split("\n"))
    module = ast.parse(source)
    assert 1 <= len(module.body) <= 12 and len(list(ast.walk(module))) <= 200
    instructions = []
    for stmt in module.body:
        op = None
        if isinstance(stmt, ast.Assign):
            target, = stmt.targets
        else:
            assert isinstance(stmt, ast.AugAssign)
            target, op = stmt.target, stmt.op
            if isinstance(op, ast.Mult):
                assert constant(stmt.value)
        if isinstance(target, ast.Tuple):
            assert op is None and isinstance(stmt.value, ast.Tuple)
            targets, exprs = target.elts, stmt.value.elts
            assert 2 <= len(targets) <= 10
        else:
            targets, exprs = [target], [stmt.value]
        keys = [part.id for part in targets]
        assert len(keys) == len(set(keys)) == len(exprs) and set(keys) <= set(names)
        for expr in exprs:
            assert len(list(ast.walk(expr))) <= 48 and depth(expr) <= 16
            for part in ast.walk(expr):
                if isinstance(part, ast.BinOp) and isinstance(part.op, ast.Mult):
                    assert constant(part.left) or constant(part.right)
        instructions.append((keys, op, exprs))
    return instructions


def trace(instructions, names, inputs):
    values = dict(zip(names, inputs))
    states = []
    for keys, op, exprs in instructions:
        results = [scalar(expr, values) for expr in exprs]
        if op is not None:
            results[0] = binary(op, values[keys[0]], results[0])
        values.update(zip(keys, results))
        states.append(tuple(values[key] for key in names))
    return states


def verify(label, source, names, expected):
    instructions = check_block(source, names)
    size = len(names)
    assert type(expected) is tuple and len(expected) == size
    for row in expected:
        assert type(row) is tuple and len(row) == size + 1
        assert all(type(v) is int for v in row)

    offsets = trace(instructions, names, (0,) * size)
    basis = [trace(instructions, names, tuple(int(i == j) for i in range(size)))
             for j in range(size)]
    for line, bias in enumerate(offsets):
        rows = tuple(tuple(column[line][i] - b for column in basis) + (b,)
                     for i, b in enumerate(bias))
        assert all(abs(v) <= 1_000_000 for row in rows for v in row), (label, line)
    assert rows == expected, (label, rows, expected)

    rng = Random(4367 + size)
    for _ in range(32):
        vector = tuple(rng.randint(-23, 23) for _ in names)
        result = trace(instructions, names, vector)[-1]
        predicted = tuple(sum(a * b for a, b in zip(row, vector + (1,))) for row in expected)
        assert result == predicted, (label, vector, result, predicted)


def check():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    assert len({entry[0] for entry in examples}) == 8
    for entry in examples:
        assert type(entry) is tuple and len(entry) == 4
        assert re.fullmatch("[a-z]{1,40}", entry[0])
        verify(*entry)
    print("Eight blocks, every prefix on zero and basis inputs, 256 additional vectors")


if __name__ == "__main__":
    check()
