"""Check the fixed matrices using only a restricted numeric syntax walk."""

import ast
import builtins
import keyword
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def has_name(expr):
    return any(isinstance(node, ast.Name) for node in ast.walk(expr))


def arithmetic(op, a, b):
    if isinstance(op, ast.Add):
        return a + b
    if isinstance(op, ast.Sub):
        return a - b
    if isinstance(op, ast.Mult):
        return a * b
    raise ValueError("unexpected arithmetic operator")


def number(expr, values):
    if isinstance(expr, ast.Name):
        return values[expr.id]
    if isinstance(expr, ast.Constant):
        assert type(expr.value) is int and 0 <= expr.value <= 1000000
        return expr.value
    if isinstance(expr, ast.UnaryOp):
        assert isinstance(expr.op, ast.USub) and isinstance(expr.operand, ast.Constant)
        return -number(expr.operand, values)
    if isinstance(expr, ast.BinOp):
        if isinstance(expr.op, ast.Mult):
            assert not (has_name(expr.left) and has_name(expr.right))
        return arithmetic(expr.op, number(expr.left, values), number(expr.right, values))
    raise ValueError("unexpected expression")


def depth(node):
    return 1 + max((depth(c) for c in ast.iter_child_nodes(node)), default=0)


def read(source, names):
    assert type(source) is str and source.isascii() and len(source) <= 1024
    assert all(c.isalnum() or c in "_ (),+-*=\n" for c in source)
    lines = source.split("\n")
    assert 1 <= len(lines) <= 12 and all(s and s[0].isalpha() for s in lines)
    tree = ast.parse(source)
    assert len(tree.body) == len(lines)
    assert len(list(ast.walk(tree))) <= 200
    plan = []
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign):
            target, = stmt.targets
            op = None
        else:
            assert isinstance(stmt, ast.AugAssign)
            target = stmt.target
            op = stmt.op
            if isinstance(op, ast.Mult):
                assert not has_name(stmt.value)
        if isinstance(target, ast.Tuple):
            assert op is None and isinstance(stmt.value, ast.Tuple)
            targets, exprs = target.elts, stmt.value.elts
            assert 2 <= len(targets) == len(exprs) <= 10
        else:
            targets, exprs = [target], [stmt.value]
        assert all(isinstance(t, ast.Name) and t.id in names for t in targets)
        keys = tuple(t.id for t in targets)
        assert len(set(keys)) == len(keys)
        for expr in exprs:
            assert len(list(ast.walk(expr))) <= 48 and depth(expr) <= 16
        plan.append((keys, op, exprs))
    return plan


def snapshots(plan, names, vector):
    values = dict(zip(names, vector))
    history = []
    for targets, op, exprs in plan:
        new = [number(expr, values) for expr in exprs]
        if op is not None:
            new[0] = arithmetic(op, values[targets[0]], new[0])
        values.update(zip(targets, new))
        history.append(tuple(values[key] for key in names))
    return history


def verify(label, source, names, expected):
    d = len(names)
    assert type(names) is tuple and 2 <= d <= 10 and len(set(names)) == d
    for name in names:
        assert type(name) is str and name.isascii() and name[0].isalpha()
        assert name.isidentifier() and not keyword.iskeyword(name)
        assert not keyword.issoftkeyword(name) and name not in vars(builtins)
    assert type(expected) is tuple and len(expected) == d
    for row in expected:
        assert type(row) is tuple and len(row) == d + 1
        assert all(type(value) is int for value in row)

    plan = read(source, names)
    base = snapshots(plan, names, (0,) * d)
    basis = [snapshots(plan, names, tuple(int(i == j) for i in range(d)))
             for j in range(d)]
    for step, offsets in enumerate(base):
        matrix = tuple(tuple(v[step][i] - offset for v in basis) + (offset,)
                       for i, offset in enumerate(offsets))
        assert all(abs(value) <= 1000000 for row in matrix for value in row)
    assert matrix == expected, (label, matrix, expected)

    rng = Random(1951 + d)
    for first in range(-16, 16):
        vector = (first,) + tuple(rng.randint(-31, 31) for _ in range(d - 1))
        actual = snapshots(plan, names, vector)[-1]
        predicted = tuple(row[-1] + sum(a * b for a, b in zip(row[:-1], vector))
                          for row in expected)
        assert actual == predicted, (label, vector, actual, predicted)


if __name__ == "__main__":
    blocks = cases()
    assert type(blocks) is tuple and len(blocks) == 8
    assert len({item[0] for item in blocks}) == 8
    for item in blocks:
        assert type(item) is tuple and len(item) == 4
        label = item[0]
        assert type(label) is str and 1 <= len(label) <= 40
        assert label.isascii() and label.isalpha() and label.islower()
        verify(*item)
    print("Eight blocks verified on the origin, every basis vector and 32 signed vectors each")
