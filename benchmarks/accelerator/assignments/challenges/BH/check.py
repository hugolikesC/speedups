"""Read the fixed examples as arithmetic trees and compare numeric snapshots."""

import ast
import builtins
import keyword
import operator
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def inspect_expr(node, names):
    if isinstance(node, ast.Name):
        assert node.id in names
        return 1, 1, False
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return 1, 1, True
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        inspect_expr(node.operand, names)
        return 2, 2, True
    assert isinstance(node, ast.BinOp) and type(node.op) in (ast.Add, ast.Sub, ast.Mult)
    a, h, fixed_a = inspect_expr(node.left, names)
    b, k, fixed_b = inspect_expr(node.right, names)
    if isinstance(node.op, ast.Mult):
        assert fixed_a or fixed_b
    return 1 + a + b, 1 + max(h, k), fixed_a and fixed_b


def scalar(node, state):
    if isinstance(node, ast.Name):
        return state[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    x, y = scalar(node.left, state), scalar(node.right, state)
    if isinstance(node.op, ast.Add):
        return x + y
    if isinstance(node.op, ast.Sub):
        return x - y
    return x * y


def verify(source, names, expected):
    assert type(source) is str and source.isascii() and len(source) <= 1024
    assert all(c.isalnum() or c in "_ (),+-*=\n" for c in source)
    assert all(s and not s.startswith(" ") for s in source.split("\n"))
    assert type(names) is tuple and 2 <= len(names) == len(set(names)) <= 10
    for name in names:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert not hasattr(builtins, name)
    d = len(names)
    assert type(expected) is tuple and len(expected) == d
    for row in expected:
        assert type(row) is tuple and len(row) == d + 1
        assert all(type(x) is int and abs(x) <= 1000000 for x in row)

    vectors = [(0,) * d]
    vectors.extend(tuple(int(i == j) for j in range(d)) for i in range(d))
    rng = Random(37681)
    for magnitude in range(2, 14):
        for sign in (1, -1):
            vectors.append((sign * magnitude,) + tuple(rng.randint(-25, 25) for _ in range(d - 1)))
    assert len(set(vectors)) == d + 25
    states = [dict(zip(names, vector)) for vector in vectors]
    snapshots = [tuple(vectors[:d + 1])]
    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}
    lines = ast.parse(source).body
    assert 1 <= len(lines) == len(source.splitlines()) <= 12
    nodes = 0
    for line in lines:
        if isinstance(line, ast.AugAssign):
            lhs, rhs = [line.target], [line.value]
            op = ops[type(line.op)]
        else:
            assert isinstance(line, ast.Assign)
            target, = line.targets
            if isinstance(target, ast.Tuple):
                assert isinstance(line.value, ast.Tuple) and 2 <= len(target.elts) <= 10
                lhs, rhs = target.elts, line.value.elts
            else:
                lhs, rhs = [target], [line.value]
            op = None
        keys = tuple(node.id for node in lhs)
        assert len(keys) == len(set(keys)) == len(rhs) and set(keys) <= set(names)
        for expression in rhs:
            count, height, fixed = inspect_expr(expression, names)
            assert count <= 48 and height <= 16
            assert op is not operator.mul or fixed
            nodes += count

        for state in states:
            results = [scalar(expr, state) for expr in rhs]
            if op is not None:
                results[0] = op(state[keys[0]], results[0])
            state.update(zip(keys, results))

        # Recover every intermediate affine row from zero and unit probes.
        current = tuple(tuple(s[name] for name in names) for s in states[:d + 1])
        snapshots.append(current)
        for i, base in enumerate(current[0]):
            assert abs(base) <= 1000000
            assert all(abs(v[i] - base) <= 1000000 for v in current[1:])

    assert nodes <= 200
    for values, state in zip(vectors, states):
        answer = tuple(row[-1] + sum(c * x for c, x in zip(row, values)) for row in expected)
        assert answer == tuple(state[name] for name in names), (source, values)
    return snapshots


def check():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and batch == cases()
    labels = set()
    identities = set()
    for item in batch:
        assert type(item) is tuple and len(item) == 4
        label, source, names, expected = item
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert len(label) <= 40 and label not in labels
        labels.add(label)
        snapshots = verify(source, names, expected)
        if snapshots[-1] == snapshots[0]:
            identities.add(label)
            assert len(snapshots) == 7 and snapshots[0] not in snapshots[1:6]
        if label == "nestedreturn":
            assert snapshots[3] == snapshots[9] and snapshots[-1] != snapshots[0]
    assert identities == {"offsetrotation", "fullshear", "reversedbalances", "interleavedcycles"}


if __name__ == "__main__":
    check()
