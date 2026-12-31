"""Validate the fixed blocks by interpreting only numeric arithmetic nodes."""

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


def inspect_block(source, names):
    assert type(source) is str and len(source) <= 1024
    assert re.fullmatch(r"[A-Za-z0-9_ (),+*=\n-]+", source)
    lines = source.split("\n")
    assert 1 <= len(lines) <= 12
    assert all(line and not line.startswith(" ") for line in lines)
    tree = ast.parse(source)
    assert len(tree.body) == len(lines) and len(list(ast.walk(tree))) <= 200
    block = []
    for line, stmt in enumerate(tree.body, 1):
        assert stmt.lineno == stmt.end_lineno == line
        op = None
        if isinstance(stmt, ast.Assign):
            assert len(stmt.targets) == 1
            target = stmt.targets[0]
            if isinstance(target, ast.Tuple):
                assert isinstance(stmt.value, ast.Tuple)
                targets, exprs = target.elts, stmt.value.elts
                assert 2 <= len(targets) == len(exprs) <= 10
                for group in (target, stmt.value):
                    text = lines[line-1][group.col_offset:group.end_col_offset]
                    assert not text.startswith("(") and not text.endswith(",")
            else:
                targets, exprs = [target], [stmt.value]
        else:
            assert isinstance(stmt, ast.AugAssign)
            op = stmt.op
            targets, exprs = [stmt.target], [stmt.value]
            if isinstance(op, ast.Mult):
                assert constant(stmt.value)
        assert all(isinstance(t, ast.Name) and t.id in names for t in targets)
        keys = tuple(t.id for t in targets)
        assert len(set(keys)) == len(keys)
        for expr in exprs:
            assert depth(expr) <= 16 and len(list(ast.walk(expr))) <= 48
            for node in ast.walk(expr):
                if isinstance(node, ast.Constant):
                    assert type(node.value) is int and 0 <= node.value <= 1_000_000
                    assert lines[line-1][node.col_offset:node.end_col_offset] == str(node.value)
                if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
                    assert constant(node.left) or constant(node.right)
        block.append((keys, exprs, op))
    return block


def combine(op, x, y):
    if isinstance(op, ast.Add):
        return x + y
    if isinstance(op, ast.Sub):
        return x - y
    if isinstance(op, ast.Mult):
        return x * y
    raise ValueError("unsupported operation")


def number(expr, env):
    if isinstance(expr, ast.Name):
        return env[expr.id]
    if isinstance(expr, ast.Constant):
        return expr.value
    if isinstance(expr, ast.UnaryOp):
        assert isinstance(expr.op, ast.USub) and isinstance(expr.operand, ast.Constant)
        return -expr.operand.value
    if isinstance(expr, ast.BinOp):
        return combine(expr.op, number(expr.left, env), number(expr.right, env))
    raise ValueError("unsupported expression")


def trace(block, names, values):
    env = dict(zip(names, values))
    history = []
    for keys, exprs, op in block:
        updates = [number(expr, env) for expr in exprs]
        if op is not None:
            updates[0] = combine(op, env[keys[0]], updates[0])
        env.update(zip(keys, updates))
        history.append(tuple(env[key] for key in names))
    return history


def check_case(label, source, names, expected):
    assert type(names) is tuple and 2 <= len(names) <= 10
    d = len(names)
    assert len(set(names)) == d
    for name in names:
        assert type(name) is str and re.fullmatch("[A-Za-z][A-Za-z_0-9]*", name)
        assert name not in vars(builtins)
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
    assert type(expected) is tuple and len(expected) == d
    for row in expected:
        assert type(row) is tuple and len(row) == d + 1
        assert all(type(value) is int for value in row)

    block = inspect_block(source, names)
    zeros = trace(block, names, (0,) * d)
    units = [trace(block, names, tuple(int(j == k) for j in range(d))) for k in range(d)]
    # Subtracting the zero response isolates each input column at every line.
    for line, bias in enumerate(zeros):
        rows = tuple(
            tuple(unit[line][i] - bias[i] for unit in units) + (bias[i],)
            for i in range(d)
        )
        assert all(abs(x) <= 1_000_000 for row in rows for x in row), (label, line)
    assert rows == expected, (label, rows, expected)

    rng = Random(518)
    for a in (-7, -2, 2, 4, 6):
        for b in (-6, -3, -1, 0, 3, 6):
            values = (a, b) + tuple(rng.randrange(-8, 9) for _ in range(d - 2))
            actual = trace(block, names, values)[-1]
            predicted = tuple(
                row[d] + sum(c * v for c, v in zip(row[:d], values))
                for row in expected
            )
            assert actual == predicted, (label, values, actual, predicted)


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    labels = set()
    for item in examples:
        assert type(item) is tuple and len(item) == 4
        label = item[0]
        assert type(label) is str and re.fullmatch("[a-z]{1,40}", label)
        assert label not in labels
        labels.add(label)
        check_case(*item)
    print("8 blocks checked on zero, each basis vector and 30 additional vectors each")


if __name__ == "__main__":
    main()
