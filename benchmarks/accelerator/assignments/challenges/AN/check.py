"""Compare the fixed coefficient rows with scalar arithmetic on syntax trees."""

import ast
import builtins
import keyword
from pathlib import Path
import re
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def properties(node, names):
    if isinstance(node, ast.Name):
        assert node.id in names
        return 1, 1, False
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return 1, 1, True
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        properties(node.operand, names)
        return 2, 2, True
    assert isinstance(node, ast.BinOp)
    assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    left, h, a = properties(node.left, names)
    right, k, b = properties(node.right, names)
    if isinstance(node.op, ast.Mult):
        assert a or b
    return left + right + 1, max(h, k) + 1, a and b


def inspect_block(source, names):
    assert type(names) is tuple and 2 <= len(names) <= 10
    assert len(names) == len(set(names))
    for name in names:
        assert type(name) is str and re.fullmatch("[A-Za-z][A-Za-z0-9_]*", name)
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    assert type(source) is str and 0 < len(source) <= 1024
    assert re.fullmatch(r"[A-Za-z0-9_ (),+*=\n-]+", source)
    lines = source.split("\n")
    assert 1 <= len(lines) <= 12 and all(s and s == s.lstrip() for s in lines)
    body = ast.parse(source).body
    assert len(body) == len(lines)
    nodes = 0
    for stmt in body:
        if isinstance(stmt, ast.Assign):
            assert len(stmt.targets) == 1
            target = stmt.targets[0]
            if isinstance(target, ast.Tuple):
                assert isinstance(stmt.value, ast.Tuple)
                targets, values = target.elts, stmt.value.elts
                assert 2 <= len(targets) == len(values) <= 10
            else:
                targets, values = [target], [stmt.value]
        else:
            assert isinstance(stmt, ast.AugAssign)
            assert isinstance(stmt.op, (ast.Add, ast.Sub, ast.Mult))
            targets, values = [stmt.target], [stmt.value]
        assert all(isinstance(t, ast.Name) and t.id in names for t in targets)
        assert len({t.id for t in targets}) == len(targets)
        for expr in values:
            width, depth, constant = properties(expr, names)
            assert width <= 48 and depth <= 16
            if isinstance(stmt, ast.AugAssign) and isinstance(stmt.op, ast.Mult):
                assert constant
            nodes += width
    assert nodes <= 200
    return body


def combine(op, left, right):
    if isinstance(op, ast.Add):
        return left + right
    if isinstance(op, ast.Sub):
        return left - right
    assert isinstance(op, ast.Mult)
    return left * right


def scalar(node, old):
    if isinstance(node, ast.Name):
        return old[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    assert isinstance(node, ast.BinOp)
    return combine(node.op, scalar(node.left, old), scalar(node.right, old))


def history(body, names, vector):
    state = dict(zip(names, vector))
    trace = []
    for stmt in body:
        old = state.copy()
        if isinstance(stmt, ast.AugAssign):
            name = stmt.target.id
            state[name] = combine(stmt.op, old[name], scalar(stmt.value, old))
        elif isinstance(stmt.targets[0], ast.Tuple):
            for name, expr in zip(stmt.targets[0].elts, stmt.value.elts):
                state[name.id] = scalar(expr, old)
        else:
            state[stmt.targets[0].id] = scalar(stmt.value, old)
        trace.append(tuple(state[name] for name in names))
    return trace


def check_case(label, source, names, expected):
    body = inspect_block(source, names)
    d = len(names)
    assert type(expected) is tuple and len(expected) == d
    for row in expected:
        assert type(row) is tuple and len(row) == d + 1
        assert all(type(v) is int and abs(v) <= 1000000 for v in row)

    zero = history(body, names, (0,) * d)
    basis = [history(body, names, tuple(int(i == j) for i in range(d))) for j in range(d)]
    for offset, *images in zip(zero, *basis):
        rows = tuple(
            tuple(image[i] - offset[i] for image in images) + (offset[i],)
            for i in range(d)
        )
        assert all(abs(value) <= 1000000 for row in rows for value in row)
    assert rows == expected, (label, rows, expected)

    for sample in range(32):
        vector = tuple(((2 * j + 3) * sample + 7 * j * j) % 41 - 20 for j in range(d))
        prediction = tuple(sum(c * x for c, x in zip(row, vector + (1,))) for row in expected)
        assert history(body, names, vector)[-1] == prediction, (label, vector)


def main():
    records = cases()
    assert type(records) is tuple and len(records) == 8
    labels = set()
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label = record[0]
        assert type(label) is str and re.fullmatch("[a-z]{1,40}", label)
        assert label not in labels
        labels.add(label)
        check_case(*record)


if __name__ == "__main__":
    main()
