"""Check fixed matrices by tracing integer values through restricted syntax."""

import ast
import builtins
import keyword
import sys
from pathlib import Path
from random import Random
from string import ascii_letters, digits

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def inspect_expr(node, names):
    if isinstance(node, ast.Name):
        assert node.id in names and isinstance(node.ctx, ast.Load)
        return 1, 1, True
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return 1, 1, False
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        inspect_expr(node.operand, names)
        return 2, 2, False
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    size, depth, variable = inspect_expr(node.left, names)
    count, height, other = inspect_expr(node.right, names)
    if isinstance(node.op, ast.Mult):
        assert not (variable and other)
    return 1 + size + count, 1 + max(depth, height), variable or other


def block(source, names):
    assert type(source) is str and len(source) <= 1024
    assert set(source) <= set(ascii_letters + digits + "_ (),+-*=\n")
    lines = source.split("\n")
    assert 1 <= len(lines) <= 12 and all(line and line == line.lstrip() for line in lines)
    tree = ast.parse(source)
    assert len(tree.body) == len(lines)
    assignments = []
    total = 0
    for line, stmt in zip(lines, tree.body):
        if isinstance(stmt, ast.AugAssign):
            assert isinstance(stmt.op, (ast.Add, ast.Sub, ast.Mult))
            targets, values, op = [stmt.target], [stmt.value], stmt.op
        else:
            assert isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
            dest = stmt.targets[0]
            op = None
            if isinstance(dest, ast.Tuple):
                assert isinstance(stmt.value, ast.Tuple)
                assert 2 <= len(dest.elts) == len(stmt.value.elts) <= 10
                assert all(not part.strip().endswith(",") for part in line.split("="))
                targets, values = dest.elts, stmt.value.elts
            else:
                targets, values = [dest], [stmt.value]
        assert all(isinstance(t, ast.Name) and t.id in names for t in targets)
        keys = tuple(t.id for t in targets)
        assert len(set(keys)) == len(keys)
        for value in values:
            size, depth, variable = inspect_expr(value, names)
            assert size <= 48 and depth <= 16
            assert not (isinstance(op, ast.Mult) and variable)
            total += size
        assignments.append((keys, values, op))
    assert total <= 200
    return assignments


def combine(op, x, y):
    if isinstance(op, ast.Add):
        return x + y
    if isinstance(op, ast.Sub):
        return x - y
    if isinstance(op, ast.Mult):
        return x * y
    raise AssertionError("unknown arithmetic operator")


def number(node, state):
    if isinstance(node, ast.Name):
        return state[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    return combine(node.op, number(node.left, state), number(node.right, state))


def trace(assignments, names, point):
    state = dict(zip(names, point))
    snapshots = []
    for keys, formulas, op in assignments:
        values = [number(expr, state) for expr in formulas]
        if op is not None:
            values[0] = combine(op, state[keys[0]], values[0])
        state.update(zip(keys, values))
        snapshots.append(tuple(state[key] for key in names))
    return snapshots


def check_one(label, source, names, expected):
    assert type(label) is str and 1 <= len(label) <= 40
    assert label.isascii() and label.isalpha() and label.islower()
    assert type(names) is tuple and 2 <= len(names) == len(set(names)) <= 10
    for name in names:
        assert type(name) is str and name.isascii() and name[0].isalpha() and name.isidentifier()
        assert name not in vars(builtins) and not keyword.iskeyword(name)
        assert not keyword.issoftkeyword(name)
    d = len(names)
    assert type(expected) is tuple and len(expected) == d
    assert any(a != b and b.startswith(a) for a in names for b in names)
    for row in expected:
        assert type(row) is tuple and len(row) == d + 1
        assert all(type(x) is int and abs(x) <= 1000000 for x in row)

    assignments = block(source, names)
    zero = trace(assignments, names, (0,) * d)
    units = [trace(assignments, names, tuple(int(j == i) for j in range(d)))
             for i in range(d)]
    for line, offsets in enumerate(zero):
        rows = tuple(tuple(unit[line][i] - c for unit in units) + (c,)
                     for i, c in enumerate(offsets))
        assert all(abs(x) <= 1000000 for row in rows for x in row), (label, line)
    assert rows == expected, (label, rows, expected)

    rng = Random(9120 + d)
    for t in range(-16, 16):
        point = (t,) + tuple(rng.randrange(-17, 18) for _ in range(d - 1))
        predicted = tuple(row[-1] + sum(x * y for x, y in zip(row, point))
                          for row in expected)
        assert predicted == trace(assignments, names, point)[-1], (label, point)


if __name__ == "__main__":
    samples = cases()
    assert type(samples) is tuple and len(samples) == 8
    assert len({case[0] for case in samples}) == 8
    for sample in samples:
        assert type(sample) is tuple and len(sample) == 4
        check_one(*sample)
    print("Verified eight blocks on zero, all unit vectors and 32 signed vectors each.")
