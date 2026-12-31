"""Check the fixed examples using scalar arithmetic on a restricted syntax tree."""

import ast
import builtins
import keyword
import operator
from pathlib import Path
import random
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}


def inspect_expr(node, names, depth=1):
    """Validate an expression and report whether it is syntactically constant."""
    assert depth <= 16
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return True
    if isinstance(node, ast.Name):
        assert node.id in names
        return False
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return inspect_expr(node.operand, names, depth + 1)
    assert isinstance(node, ast.BinOp) and type(node.op) in OPS
    left = inspect_expr(node.left, names, depth + 1)
    right = inspect_expr(node.right, names, depth + 1)
    assert not isinstance(node.op, ast.Mult) or left or right
    return left and right


def parts(node):
    return node.elts if isinstance(node, ast.Tuple) else [node]


def read_block(source, names):
    assert type(source) is str and 1 <= len(source) <= 1024
    assert re.fullmatch(r"[a-zA-Z0-9_ (),+*=\n-]+", source)
    lines = source.split("\n")
    tree = ast.parse(source)
    assert 1 <= len(lines) == len(tree.body) <= 12
    assert sum(1 for _ in ast.walk(tree)) <= 200
    steps = []
    for line, stmt in zip(lines, tree.body):
        assert line and line[0].isalpha() and not line.rstrip().endswith(",")
        if isinstance(stmt, ast.Assign):
            assert len(stmt.targets) == 1
            targets = parts(stmt.targets[0])
            op = None
        else:
            assert isinstance(stmt, ast.AugAssign) and type(stmt.op) in OPS
            targets = [stmt.target]
            op = type(stmt.op)
        exprs = parts(stmt.value)
        assert 1 <= len(targets) == len(exprs) <= len(names)
        if len(targets) > 1:
            depth = commas = 0
            for token in line.split("=", 1)[1]:
                depth += (token == "(") - (token == ")")
                commas += token == "," and depth == 0
            assert commas == len(targets) - 1
        assert all(isinstance(t, ast.Name) and t.id in names for t in targets)
        ids = [t.id for t in targets]
        assert len(set(ids)) == len(ids)
        for expr in exprs:
            assert sum(1 for _ in ast.walk(expr)) <= 48
            constant = inspect_expr(expr, names)
            assert op is not ast.Mult or constant
        steps.append((ids, exprs, op))
    return steps


def number(node, env):
    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    return OPS[type(node.op)](number(node.left, env), number(node.right, env))


def history(steps, names, vector):
    env = dict(zip(names, vector))
    rows = []
    for ids, exprs, op in steps:
        values = [number(expr, env) for expr in exprs]
        if op is not None:
            values[0] = OPS[op](env[ids[0]], values[0])
        env.update(zip(ids, values))
        rows.append(tuple(env[name] for name in names))
    return rows


def check(label, source, names, expected):
    assert type(label) is str and re.fullmatch("[a-z]{1,40}", label)
    assert type(names) is tuple and 2 <= len(names) == len(set(names)) <= 10
    for name in names:
        assert type(name) is str and re.fullmatch("[A-Za-z][A-Za-z0-9_]*", name)
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    d = len(names)
    assert type(expected) is tuple and len(expected) == d
    for row in expected:
        assert type(row) is tuple and len(row) == d + 1
        assert all(type(x) is int for x in row)

    steps = read_block(source, names)
    offsets = history(steps, names, (0,) * d)
    basis = [history(steps, names, tuple(int(i == j) for i in range(d)))
             for j in range(d)]
    for k, bias in enumerate(offsets):
        matrix = tuple(tuple(trace[k][i] - b for trace in basis) + (b,)
                       for i, b in enumerate(bias))
        assert all(abs(x) <= 1_000_000 for row in matrix for x in row), (label, k)
    assert matrix == expected, (label, matrix, expected)

    rng = random.Random(7249 + d)
    for first in range(-16, 16):
        vector = (first,) + tuple(rng.randrange(-19, 20) for _ in names[1:])
        actual = history(steps, names, vector)[-1]
        predicted = tuple(sum(a * x for a, x in zip(row, vector)) + row[-1]
                          for row in expected)
        assert actual == predicted, (label, vector, actual, predicted)


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    assert all(type(item) is tuple and len(item) == 4 for item in examples)
    assert len({item[0] for item in examples}) == 8
    for item in examples:
        check(*item)
    print("Checked 8 blocks on zero, every basis vector and 32 signed vectors each.")


if __name__ == "__main__":
    main()
