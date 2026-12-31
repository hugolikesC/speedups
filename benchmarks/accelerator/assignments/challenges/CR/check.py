"""Check the fixed examples with scalar arithmetic on a restricted syntax tree."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def constant(node, names, depth=1):
    """Validate an expression and report whether it contains no variable."""
    assert depth <= 16
    if isinstance(node, ast.Name):
        assert node.id in names
        return False
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return True
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return constant(node.operand, names, depth + 1)
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    left = constant(node.left, names, depth + 1)
    right = constant(node.right, names, depth + 1)
    assert not isinstance(node.op, ast.Mult) or left or right
    return left and right


def statements(source, names):
    assert type(source) is str and source.isascii() and 1 <= len(source) <= 1024
    assert all(c.isalnum() or c in "_ (),+-*=\n" for c in source)
    lines = source.split("\n")
    assert all(line and line[0].isalpha() and not line.endswith(",") for line in lines)
    tree = ast.parse(source)
    assert 1 <= len(tree.body) == len(lines) <= 12
    assert len(list(ast.walk(tree))) <= 200
    for statement in tree.body:
        op = None
        if isinstance(statement, ast.AugAssign):
            op = statement.op
            assert isinstance(op, (ast.Add, ast.Sub, ast.Mult))
            targets, values = [statement.target], [statement.value]
        else:
            assert isinstance(statement, ast.Assign) and len(statement.targets) == 1
            target = statement.targets[0]
            if isinstance(target, ast.Tuple):
                assert isinstance(statement.value, ast.Tuple)
                targets, values = target.elts, statement.value.elts
                assert 2 <= len(targets) <= 10
            else:
                targets, values = [target], [statement.value]
        ids = tuple(t.id for t in targets)
        assert len(set(ids)) == len(ids) == len(values)
        assert all(name in names for name in ids)
        for expr in values:
            assert len(list(ast.walk(expr))) <= 48
            fixed = constant(expr, names)
            assert not isinstance(op, ast.Mult) or fixed
        yield ids, values, op


def arithmetic(op, left, right):
    if isinstance(op, ast.Add):
        return left + right
    if isinstance(op, ast.Sub):
        return left - right
    if isinstance(op, ast.Mult):
        return left * right
    raise AssertionError("unexpected operation")


def scalar(node, fields):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return fields[node.id]
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    return arithmetic(node.op, scalar(node.left, fields), scalar(node.right, fields))


def history(block, names, initial):
    fields = dict(zip(names, initial))
    result = []
    for ids, exprs, op in block:
        values = [scalar(expr, fields) for expr in exprs]
        if op is not None:
            values[0] = arithmetic(op, fields[ids[0]], values[0])
        fields.update(zip(ids, values))
        result.append(tuple(fields[name] for name in names))
    return result


def verify(label, source, names, expected):
    d = len(names)
    assert type(names) is tuple and 2 <= d == len(set(names)) <= 10
    for name in names:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    assert type(expected) is tuple and len(expected) == d
    for row in expected:
        assert type(row) is tuple and len(row) == d + 1
        assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)

    block = tuple(statements(source, names))
    zero = history(block, names, (0,) * d)
    probes = [history(block, names, tuple(int(i == j) for i in range(d))) for j in range(d)]
    for line, offsets in enumerate(zero):
        rows = tuple(tuple(probe[line][i] - c for probe in probes) + (c,)
                     for i, c in enumerate(offsets))
        assert all(abs(x) <= 1_000_000 for row in rows for x in row), (label, line)
    assert rows == expected, (label, rows, expected)

    for k in range(31):
        vector = tuple((7*k + j*k*k + 3*j*j) % 31 - 15 for j in range(d))
        got = history(block, names, vector)[-1]
        predicted = tuple(sum(a * x for a, x in zip(row, vector)) + row[-1] for row in expected)
        assert got == predicted, (label, vector, got, predicted)


if __name__ == "__main__":
    records = cases()
    assert type(records) is tuple and len(records) == 8
    assert len({case[0] for case in records}) == 8
    for case in records:
        assert type(case) is tuple and len(case) == 4
        name, text, _, _ = case
        assert name.isascii() and name.isalpha() and name.islower() and len(name) <= 40
        assert "--" in text and " " not in text
        verify(*case)
    print("Verified eight blocks on zero, every basis vector and 31 signed vectors each.")
