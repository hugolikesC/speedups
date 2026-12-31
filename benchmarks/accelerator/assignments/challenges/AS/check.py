"""Check affine rows against numeric arithmetic on fixed syntax trees."""

import ast
import builtins
import keyword
from pathlib import Path
from random import Random
import re
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def describe(node, names):
    if isinstance(node, ast.Name):
        assert node.id in names
        return 1, 1, False
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 10**6
        return 1, 1, True
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        assert node.operand.col_offset == node.col_offset + 1
        describe(node.operand, names)
        return 2, 2, True
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    lc, lh, left = describe(node.left, names)
    rc, rh, right = describe(node.right, names)
    if isinstance(node.op, ast.Mult):
        assert left or right
    return 1 + lc + rc, 1 + max(lh, rh), left and right


def read_block(source, names):
    assert type(names) is tuple and 2 <= len(names) <= 10 and len(set(names)) == len(names)
    for name in names:
        assert type(name) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name)
        assert name not in vars(builtins)
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
    assert type(source) is str and len(source) <= 1024
    assert re.fullmatch(r"[A-Za-z0-9_+*=, ()\n-]+", source)
    lines = source.split("\n")
    assert 1 <= len(lines) <= 12 and all(s and not s.startswith(" ") for s in lines)
    body = ast.parse(source).body
    assert len(body) == len(lines)
    result = []
    total = 0
    for statement in body:
        op = None
        if isinstance(statement, ast.AugAssign):
            op = statement.op
            assert isinstance(op, (ast.Add, ast.Sub, ast.Mult))
            targets, terms = (statement.target,), (statement.value,)
        else:
            assert isinstance(statement, ast.Assign) and len(statement.targets) == 1
            target = statement.targets[0]
            if isinstance(target, ast.Tuple):
                assert isinstance(statement.value, ast.Tuple)
                targets, terms = target.elts, statement.value.elts
                assert 2 <= len(targets) == len(terms) <= 10
            else:
                targets, terms = (target,), (statement.value,)
        assert all(isinstance(t, ast.Name) and t.id in names for t in targets)
        keys = tuple(t.id for t in targets)
        assert len(set(keys)) == len(keys)
        for term in terms:
            count, depth, constant = describe(term, names)
            assert count <= 48 and depth <= 16
            assert not isinstance(op, ast.Mult) or constant
            total += count
        result.append((keys, op, terms))
    assert total <= 200
    return result


def arithmetic(op, a, b):
    if isinstance(op, ast.Add):
        return a + b
    if isinstance(op, ast.Sub):
        return a - b
    assert isinstance(op, ast.Mult)
    return a * b


def value(node, state):
    if isinstance(node, ast.Name):
        return state[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    assert isinstance(node, ast.BinOp)
    return arithmetic(node.op, value(node.left, state), value(node.right, state))


def trace(block, names, vector):
    state = dict(zip(names, vector))
    for keys, op, terms in block:
        incoming = tuple(value(term, state) for term in terms)
        if op is not None:
            incoming = (arithmetic(op, state[keys[0]], incoming[0]),)
        state.update(zip(keys, incoming))
        yield tuple(state[key] for key in names)


def main():
    records = cases()
    assert type(records) is tuple and len(records) == 8
    labels = set()
    wide = 0
    rng = Random(702)
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, source, names, expected = record
        assert type(label) is str and re.fullmatch("[a-z]{1,40}", label)
        assert label not in labels
        labels.add(label)
        block = read_block(source, names)
        wide += any(len(keys) == 10 for keys, _, _ in block)
        d = len(names)
        assert type(expected) is tuple and len(expected) == d
        for row in expected:
            assert type(row) is tuple and len(row) == d + 1
            assert all(type(x) is int and abs(x) <= 10**6 for x in row)

        zero = trace(block, names, (0,) * d)
        basis = [trace(block, names, tuple(int(i == j) for i in range(d))) for j in range(d)]
        for offset, *columns in zip(zero, *basis):
            rows = tuple(
                tuple(column[i] - base for column in columns) + (base,)
                for i, base in enumerate(offset)
            )
            assert all(abs(x) <= 10**6 for row in rows for x in row)
        assert rows == expected, (label, rows, expected)
        for first in rng.sample(range(-25, 26), 32):
            vector = (first,) + tuple(rng.randint(-25, 25) for _ in names[1:])
            prediction = tuple(sum(x * y for x, y in zip(row, vector + (1,))) for row in expected)
            assert tuple(trace(block, names, vector))[-1] == prediction, (label, vector)
    assert wide == 5


if __name__ == "__main__":
    main()
