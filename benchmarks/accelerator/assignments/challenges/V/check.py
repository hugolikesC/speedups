"""Check fixed assignment examples using only explicit integer operations."""

import ast
import builtins
import keyword
from pathlib import Path
from random import Random
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def uses_name(node, source, names, depth=1):
    """Validate the expression and record syntactic dependence on a variable."""
    assert depth <= 16
    if isinstance(node, ast.Name):
        assert node.id in names
        return True
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        assert ast.get_source_segment(source, node) == str(node.value)
        return False
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return uses_name(node.operand, source, names, depth + 1)
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    left = uses_name(node.left, source, names, depth + 1)
    right = uses_name(node.right, source, names, depth + 1)
    assert not (isinstance(node.op, ast.Mult) and left and right)
    return left or right


def statements(source, names):
    assert type(source) is str and len(source) <= 1024
    assert re.fullmatch(r"[a-zA-Z0-9_ (),+*=\n-]+", source)
    lines = source.split("\n")
    assert 1 <= len(lines) <= 12 and all(line and line == line.strip() for line in lines)
    tree = ast.parse(source)
    assert len(list(ast.walk(tree))) <= 200 and len(tree.body) == len(lines)
    for stmt, line in zip(tree.body, lines):
        assert stmt.lineno == stmt.end_lineno
        if isinstance(stmt, ast.Assign):
            assert len(stmt.targets) == 1
            target = stmt.targets[0]
            op = None
        else:
            assert isinstance(stmt, ast.AugAssign) and isinstance(stmt.op, (ast.Add, ast.Sub, ast.Mult))
            target = stmt.target
            op = stmt.op
        if isinstance(target, ast.Tuple):
            assert op is None and isinstance(stmt.value, ast.Tuple)
            left, right = line.split("=")
            assert not left.startswith("(") and not right.lstrip().startswith("(")
            assert not left.rstrip().endswith(",") and not right.endswith(",")
            targets, exprs = target.elts, stmt.value.elts
            assert 2 <= len(targets) == len(exprs) <= 10
        else:
            targets, exprs = (target,), (stmt.value,)
        assert all(isinstance(t, ast.Name) and t.id in names for t in targets)
        assert len({t.id for t in targets}) == len(targets)
        for expr in exprs:
            assert len(list(ast.walk(expr))) <= 48
            variable = uses_name(expr, source, names)
            assert not (isinstance(op, ast.Mult) and variable)
        yield tuple(t.id for t in targets), op, exprs


def arithmetic(op, left, right):
    if isinstance(op, ast.Add):
        return left + right
    if isinstance(op, ast.Sub):
        return left - right
    if isinstance(op, ast.Mult):
        return left * right
    raise AssertionError("unexpected operator")


def number(node, env):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -number(node.operand, env)
    if isinstance(node, ast.BinOp):
        return arithmetic(node.op, number(node.left, env), number(node.right, env))
    raise AssertionError("unexpected expression")


def trace(block, names, vector):
    env = dict(zip(names, vector))
    history = []
    for targets, op, exprs in block:
        values = tuple(number(expr, env) for expr in exprs)
        if op is not None:
            values = (arithmetic(op, env[targets[0]], values[0]),)
        env.update(zip(targets, values))
        history.append(tuple(env[name] for name in names))
    return history


def check_block(label, source, names, expected):
    assert type(label) is str and re.fullmatch("[a-z]{1,40}", label)
    d = len(names)
    assert type(names) is tuple and 2 <= d <= 10 and len(set(names)) == d
    for name in names:
        assert type(name) is str and re.fullmatch("[a-zA-Z][a-zA-Z0-9_]*", name)
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    assert type(expected) is tuple and len(expected) == d
    for row in expected:
        assert type(row) is tuple and len(row) == d + 1 and all(type(v) is int for v in row)

    block = tuple(statements(source, names))
    zero = trace(block, names, (0,) * d)
    basis = [trace(block, names, tuple(int(i == j) for i in range(d))) for j in range(d)]
    for line, offsets in enumerate(zero):
        rows = tuple(
            tuple(history[line][i] - offset for history in basis) + (offset,)
            for i, offset in enumerate(offsets)
        )
        assert all(abs(v) <= 1_000_000 for row in rows for v in row), (label, line)
    assert rows == expected, (label, rows, expected)

    rng = Random(34017 + d)
    vectors = [tuple(rng.randint(-19, 19) for _ in names) for _ in range(24)]
    assert len(set(vectors)) >= 20
    for vector in vectors:
        predicted = tuple(
            row[-1] + sum(a * x for a, x in zip(row[:-1], vector)) for row in expected
        )
        assert trace(block, names, vector)[-1] == predicted, (label, vector)


def check():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    assert len({entry[0] for entry in examples}) == 8
    for entry in examples:
        assert type(entry) is tuple and len(entry) == 4
        check_block(*entry)


if __name__ == "__main__":
    check()
