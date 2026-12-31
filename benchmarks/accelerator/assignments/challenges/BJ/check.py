"""Check fixed examples by walking arithmetic syntax and tracking numeric values."""

import ast
import builtins
import keyword
from pathlib import Path
from random import Random
import string
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def constant(node, names, source, depth=1):
    """Check the expression grammar and return syntactic constancy."""
    assert depth <= 16
    if isinstance(node, ast.Name):
        assert node.id in names
        return False
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        assert ast.get_source_segment(source, node) == str(node.value)
        return True
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return constant(node.operand, names, source, depth + 1)
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    left = constant(node.left, names, source, depth + 1)
    right = constant(node.right, names, source, depth + 1)
    if isinstance(node.op, ast.Mult):
        assert left or right
    return left and right


def inspect_block(source, names):
    assert type(source) is str and 1 <= len(source) <= 1024
    assert set(source) <= set(string.ascii_letters + string.digits + "_ (),+-*=\n")
    lines = source.split("\n")
    assert 1 <= len(lines) <= 12 and all(line and line[0].isalpha() for line in lines)
    block = ast.parse(source)
    assert len(block.body) == len(lines)
    assert sum(1 for _ in ast.walk(block)) <= 200
    instructions = []
    for line, statement in zip(lines, block.body):
        assert statement.lineno == statement.end_lineno
        if isinstance(statement, ast.Assign):
            assert len(statement.targets) == 1
            target = statement.targets[0]
            op = None
        else:
            assert isinstance(statement, ast.AugAssign)
            target, op = statement.target, statement.op
            assert isinstance(op, (ast.Add, ast.Sub, ast.Mult))
        if isinstance(target, ast.Tuple):
            assert op is None and isinstance(statement.value, ast.Tuple)
            targets, values = target.elts, statement.value.elts
            assert 2 <= len(targets) == len(values) <= 10
            assert not line.split("=")[0].rstrip().endswith(",")
            assert not line.rstrip().endswith(",")
            assert ast.get_source_segment(source, statement.value)[0] != "("
        else:
            targets, values = [target], [statement.value]
        assert all(isinstance(t, ast.Name) and t.id in names for t in targets)
        ids = tuple(t.id for t in targets)
        assert len(set(ids)) == len(ids)
        for value in values:
            assert sum(1 for _ in ast.walk(value)) <= 48
            fixed = constant(value, names, source)
            assert not isinstance(op, ast.Mult) or fixed
        instructions.append((ids, values, op))
    return instructions


def combine(op, a, b):
    if isinstance(op, ast.Add):
        return a + b
    if isinstance(op, ast.Sub):
        return a - b
    if isinstance(op, ast.Mult):
        return a * b
    raise AssertionError("unexpected operator")


def read(node, values):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return values[node.id]
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    if isinstance(node, ast.BinOp):
        return combine(node.op, read(node.left, values), read(node.right, values))
    raise AssertionError("unexpected expression")


def trace(instructions, names, vector):
    current = dict(zip(names, vector))
    snapshots = []
    for targets, operands, op in instructions:
        results = [read(expr, current) for expr in operands]
        if op is not None:
            results[0] = combine(op, current[targets[0]], results[0])
        current.update(zip(targets, results))
        snapshots.append(tuple(current[key] for key in names))
    return snapshots


def verify(label, source, names, expected):
    assert type(names) is tuple and 2 <= len(names) <= 10
    assert len(set(names)) == len(names)
    for name in names:
        assert type(name) is str and name.isascii() and name[0].isalpha() and name.isidentifier()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    d = len(names)
    assert type(expected) is tuple and len(expected) == d
    for row in expected:
        assert type(row) is tuple and len(row) == d + 1
        assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)

    instructions = inspect_block(source, names)
    offsets = trace(instructions, names, (0,) * d)
    columns = [
        trace(instructions, names, tuple(int(i == j) for i in range(d)))
        for j in range(d)
    ]
    for step, origin in enumerate(offsets):
        rows = tuple(
            tuple(col[step][i] - b for col in columns) + (b,)
            for i, b in enumerate(origin)
        )
        assert all(abs(v) <= 1_000_000 for row in rows for v in row), (label, step, rows)
    assert rows == expected, (label, rows, expected)

    rng = Random(5410 + d)
    vectors = {tuple(rng.randint(-7, 7) for _ in names) for _ in range(40)}
    assert len(vectors) >= 20
    for vector in vectors:
        predicted = tuple(
            sum(c * v for c, v in zip(row, vector)) + row[-1] for row in expected
        )
        actual = trace(instructions, names, vector)[-1]
        assert actual == predicted, (label, vector, actual, predicted)
    return len(vectors)


def main():
    blocks = cases()
    assert type(blocks) is tuple and len(blocks) == 8 and blocks == cases()
    labels = set()
    count = 0
    for case in blocks:
        assert type(case) is tuple and len(case) == 4
        label = case[0]
        assert type(label) is str and 1 <= len(label) <= 40
        assert set(label) <= set(string.ascii_lowercase) and label not in labels
        labels.add(label)
        count += verify(*case)
    print(f"Checked {len(labels)} blocks on {count} small vectors plus all zero and basis probes.")


if __name__ == "__main__":
    main()
