"""Check fixed cases by reading the syntax tree and doing scalar arithmetic."""

import ast
import builtins
import keyword
from pathlib import Path
from random import Random
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def depth(node):
    return 1 + max((depth(child) for child in ast.iter_child_nodes(node)), default=0)


def constant(node):
    return not any(isinstance(part, ast.Name) for part in ast.walk(node))


def read_lines(source, names):
    assert type(source) is str and 1 <= len(source) <= 1024
    assert re.fullmatch(r"[a-zA-Z0-9_ (),+*=\n-]+", source)
    lines = source.split("\n")
    tree = ast.parse(source)
    assert 1 <= len(tree.body) == len(lines) <= 12
    assert len(list(ast.walk(tree))) <= 200
    instructions = []
    for line, stmt in zip(lines, tree.body):
        assert line and not line.startswith(" ") and stmt.lineno == stmt.end_lineno
        if isinstance(stmt, ast.AugAssign):
            assert isinstance(stmt.target, ast.Name)
            assert isinstance(stmt.op, (ast.Add, ast.Sub, ast.Mult))
            if isinstance(stmt.op, ast.Mult):
                assert constant(stmt.value)
            targets, exprs, op = [stmt.target], [stmt.value], stmt.op
        else:
            assert isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
            left = stmt.targets[0]
            op = None
            if isinstance(left, ast.Tuple):
                assert isinstance(stmt.value, ast.Tuple)
                targets, exprs = left.elts, stmt.value.elts
                assert 2 <= len(targets) == len(exprs) <= 10
                assert left.col_offset == targets[0].col_offset
                assert left.end_col_offset == targets[-1].end_col_offset
                assert stmt.value.col_offset == exprs[0].col_offset
                assert stmt.value.end_col_offset == exprs[-1].end_col_offset
            else:
                targets, exprs = [left], [stmt.value]
        assert all(isinstance(target, ast.Name) for target in targets)
        keys = tuple(target.id for target in targets)
        assert len(keys) == len(set(keys)) and set(keys) <= set(names)
        for expr in exprs:
            assert depth(expr) <= 16 and len(list(ast.walk(expr))) <= 48
            for part in ast.walk(expr):
                if isinstance(part, ast.Constant):
                    assert type(part.value) is int and 0 <= part.value <= 1000000
                    assert line[part.col_offset:part.end_col_offset] == str(part.value)
                elif isinstance(part, ast.BinOp) and isinstance(part.op, ast.Mult):
                    assert constant(part.left) or constant(part.right)
        instructions.append((keys, exprs, op))
    return instructions


def arithmetic(op, a, b):
    if isinstance(op, ast.Add):
        return a + b
    if isinstance(op, ast.Sub):
        return a - b
    if isinstance(op, ast.Mult):
        return a * b
    raise ValueError("unexpected operator")


def value(node, env):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        assert isinstance(node.operand, ast.Constant)
        return -node.operand.value
    if isinstance(node, ast.BinOp):
        return arithmetic(node.op, value(node.left, env), value(node.right, env))
    raise ValueError("unexpected expression")


def trace(instructions, names, vector):
    env = dict(zip(names, vector))
    snapshots = []
    for keys, exprs, op in instructions:
        results = [value(expr, env) for expr in exprs]
        if op is not None:
            results[0] = arithmetic(op, env[keys[0]], results[0])
        env.update(zip(keys, results))
        snapshots.append(tuple(env[name] for name in names))
    return snapshots


def check(label, source, names, expected):
    assert type(label) is str and re.fullmatch("[a-z]{1,40}", label)
    assert type(names) is tuple and 2 <= len(names) == len(set(names)) <= 10
    for name in names:
        assert type(name) is str and re.fullmatch("[A-Za-z][A-Za-z0-9_]*", name)
        assert not (keyword.iskeyword(name) or keyword.issoftkeyword(name))
        assert name not in vars(builtins)
    d = len(names)
    assert type(expected) is tuple and len(expected) == d
    for row in expected:
        assert type(row) is tuple and len(row) == d + 1
        assert all(type(x) is int and abs(x) <= 1000000 for x in row)

    instructions = read_lines(source, names)
    offsets = trace(instructions, names, (0,) * d)
    basis = [tuple(int(i == j) for i in range(d)) for j in range(d)]
    samples = [trace(instructions, names, x) for x in basis]
    for step, bias in enumerate(offsets):
        rows = tuple(
            tuple(sample[step][i] - b for sample in samples) + (b,)
            for i, b in enumerate(bias)
        )
        assert all(abs(x) <= 1000000 for row in rows for x in row), (label, step)
    assert rows == expected, (label, rows, expected)

    rng = Random(54001 + d)
    vectors = [
        (sign * first,) + tuple(rng.randint(-12, 12) for _ in names[1:])
        for first in range(2, 14)
        for sign in (-1, 1)
    ]
    assert len(set(vectors)) == 24
    for vector in vectors:
        observed = trace(instructions, names, vector)[-1]
        predicted = tuple(
            row[-1] + sum(a * x for a, x in zip(row[:-1], vector))
            for row in expected
        )
        assert observed == predicted, (label, vector, observed, predicted)


if __name__ == "__main__":
    items = cases()
    assert type(items) is tuple and len(items) == 8
    assert all(type(item) is tuple and len(item) == 4 for item in items)
    assert len({item[0] for item in items}) == 8
    for item in items:
        check(*item)
    print("Eight blocks verified on zero, every basis vector and 24 signed inputs each")
