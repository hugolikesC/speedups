"""Check the fixed examples by walking syntax trees with scalar integers."""

import ast
import builtins
import keyword
from pathlib import Path
import random
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def constant(node, names, source, depth=1):
    """Check the allowed expression grammar and report syntactic constancy."""
    assert depth <= 16
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        assert ast.get_source_segment(source, node) == str(node.value)
        return True
    if isinstance(node, ast.Name):
        assert node.id in names
        return False
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        assert isinstance(node.operand, ast.Constant)
        return constant(node.operand, names, source, depth + 1)
    assert isinstance(node, ast.BinOp)
    assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    left = constant(node.left, names, source, depth + 1)
    right = constant(node.right, names, source, depth + 1)
    if isinstance(node.op, ast.Mult):
        assert left or right
    return left and right


def read_block(source, names):
    assert type(source) is str and len(source) <= 1024
    assert re.fullmatch(r"[a-zA-Z0-9_ (),+*=\n-]+", source)
    lines = source.split("\n")
    assert 1 <= len(lines) <= 12
    assert all(line and line == line.lstrip() for line in lines)
    tree = ast.parse(source)
    assert len(tree.body) == len(lines)
    assert sum(1 for _ in ast.walk(tree)) <= 200
    program = []
    for line, stmt in zip(lines, tree.body):
        assert stmt.lineno == stmt.end_lineno
        if isinstance(stmt, ast.Assign):
            assert len(stmt.targets) == 1
            target = stmt.targets[0]
            op = None
        else:
            assert isinstance(stmt, ast.AugAssign)
            assert isinstance(stmt.op, (ast.Add, ast.Sub, ast.Mult))
            target = stmt.target
            op = stmt.op
        if isinstance(target, ast.Tuple):
            assert op is None and isinstance(stmt.value, ast.Tuple)
            assert 2 <= len(target.elts) == len(stmt.value.elts) <= 10
            left, right = line.split("=")
            for part in (left.strip(), right.strip()):
                assert not part.endswith(",")
                assert not (part.startswith("(") and part.endswith(")"))
            targets, terms = target.elts, stmt.value.elts
        else:
            targets, terms = [target], [stmt.value]
        assert all(isinstance(t, ast.Name) and t.id in names for t in targets)
        fields = tuple(t.id for t in targets)
        assert len(set(fields)) == len(fields)
        for term in terms:
            assert sum(1 for _ in ast.walk(term)) <= 48
            is_constant = constant(term, names, source)
            if isinstance(op, ast.Mult):
                assert is_constant
        program.append((fields, terms, op))
    return program


def combine(op, a, b):
    if isinstance(op, ast.Add):
        return a + b
    if isinstance(op, ast.Sub):
        return a - b
    if isinstance(op, ast.Mult):
        return a * b
    raise AssertionError("unexpected operator")


def number(node, old):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return old[node.id]
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    if isinstance(node, ast.BinOp):
        return combine(node.op, number(node.left, old), number(node.right, old))
    raise AssertionError("unexpected expression")


def trace(program, names, start):
    current = dict(zip(names, start))
    snapshots = []
    for fields, terms, op in program:
        values = tuple(number(term, current) for term in terms)
        if op is not None:
            values = (combine(op, current[fields[0]], values[0]),)
        current.update(zip(fields, values))
        snapshots.append(tuple(current[name] for name in names))
    return snapshots


def verify(label, source, names, expected, rng):
    assert type(names) is tuple and 2 <= len(names) <= 10
    assert len(set(names)) == len(names)
    for name in names:
        assert type(name) is str and re.fullmatch("[a-zA-Z][a-zA-Z0-9_]*", name)
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    d = len(names)
    assert type(expected) is tuple and len(expected) == d
    for row in expected:
        assert type(row) is tuple and len(row) == d + 1
        assert all(type(v) is int and abs(v) <= 1000000 for v in row)

    program = read_block(source, names)
    zeros = trace(program, names, (0,) * d)
    basis = [trace(program, names, tuple(int(i == j) for i in range(d)))
             for j in range(d)]
    # Affinity follows from the grammar. The zero trace gives the offset
    # after each line and subtracting it reveals each column separately.
    for line, offsets in enumerate(zeros):
        rows = tuple(
            tuple(column[line][i] - bias for column in basis) + (bias,)
            for i, bias in enumerate(offsets)
        )
        assert all(abs(v) <= 1000000 for row in rows for v in row), (label, line)
    assert rows == expected, (label, rows, expected)

    vectors = [(-1,) * d, (1,) * d]
    vectors.extend(tuple(rng.randint(-20, 20) for _ in names) for _ in range(24))
    assert len(set(vectors)) >= 20
    for start in vectors:
        predicted = tuple(
            row[-1] + sum(a * x for a, x in zip(row[:-1], start))
            for row in expected
        )
        actual = trace(program, names, start)[-1]
        assert predicted == actual, (label, start, predicted, actual)


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    labels = set()
    rng = random.Random(54)
    for case in examples:
        assert type(case) is tuple and len(case) == 4
        label = case[0]
        assert type(label) is str and re.fullmatch("[a-z]{1,40}", label)
        assert label not in labels
        labels.add(label)
        verify(*case, rng)
    print("Eight blocks checked on zero, all basis vectors and 26 other vectors each.")


if __name__ == "__main__":
    main()
