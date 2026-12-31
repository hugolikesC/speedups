"""Prove the rows on an affine basis and check extra signed input vectors."""

import ast
import builtins
import keyword
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def depth(node):
    return 1 + max((depth(child) for child in ast.iter_child_nodes(node)), default=0)


def constant(node):
    return not any(isinstance(n, ast.Name) for n in ast.walk(node))


def combine(op, left, right):
    if isinstance(op, ast.Add):
        return left + right
    if isinstance(op, ast.Sub):
        return left - right
    if isinstance(op, ast.Mult):
        return left * right
    raise AssertionError("unexpected operator")


def number(node, values):
    if isinstance(node, ast.Name):
        return values[node.id]
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -number(node.operand, values)
    assert isinstance(node, ast.BinOp)
    return combine(node.op, number(node.left, values), number(node.right, values))


def inspect_block(source, names):
    assert type(names) is tuple and 2 <= len(names) <= 10 and len(set(names)) == len(names)
    for name in names:
        assert re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name)
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    assert type(source) is str and len(source) <= 1024
    assert re.fullmatch(r"[A-Za-z0-9_ (),+*=\n-]+", source)
    lines = source.split("\n")
    assert 1 <= len(lines) <= 12 and all(line and line[0] != " " for line in lines)
    tree = ast.parse(source)
    assert len(tree.body) == len(lines) and len(list(ast.walk(tree))) <= 200
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
            assert constant(node.left) or constant(node.right)
    plan = []
    for item in tree.body:
        if isinstance(item, ast.AugAssign):
            targets, exprs, op = [item.target], [item.value], item.op
            if isinstance(op, ast.Mult):
                assert constant(item.value)
        else:
            assert isinstance(item, ast.Assign)
            target, = item.targets
            op = None
            if isinstance(target, ast.Tuple):
                assert isinstance(item.value, ast.Tuple)
                targets, exprs = target.elts, item.value.elts
                assert 2 <= len(targets) <= 10
            else:
                targets, exprs = [target], [item.value]
        ids = [target.id for target in targets]
        assert len(set(ids)) == len(ids) == len(exprs) and set(ids) <= set(names)
        for expr in exprs:
            assert len(list(ast.walk(expr))) <= 48 and depth(expr) <= 16
        plan.append((ids, exprs, op))
    return plan


def snapshots(plan, names, vector):
    values = dict(zip(names, vector))
    for ids, exprs, op in plan:
        rhs = [number(expr, values) for expr in exprs]
        if op is not None:
            rhs[0] = combine(op, values[ids[0]], rhs[0])
        values.update(zip(ids, rhs))
        yield tuple(values[name] for name in names)


def verify(label, source, names, expected):
    plan = inspect_block(source, names)
    d = len(names)
    assert type(expected) is tuple and len(expected) == d
    for row in expected:
        assert type(row) is tuple and len(row) == d + 1
        assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)

    # Subtract the zero response from each basis response after every line.
    origin = list(snapshots(plan, names, (0,) * d))
    columns = []
    for j in range(d):
        unit = tuple(int(i == j) for i in range(d))
        columns.append(list(snapshots(plan, names, unit)))
    for k, baseline in enumerate(origin):
        rows = tuple(tuple(col[k][i] - offset for col in columns) + (offset,)
                     for i, offset in enumerate(baseline))
        assert all(abs(x) <= 1_000_000 for row in rows for x in row), (label, k)
    assert rows == expected, (label, rows, expected)

    for first in range(-12, 12):
        vector = (first,) + tuple((first * j * j + j * 7) % 23 - 11 for j in range(1, d))
        actual = list(snapshots(plan, names, vector))[-1]
        predicted = tuple(row[-1] + sum(row[j] * vector[j] for j in range(d))
                          for row in expected)
        assert actual == predicted, (label, vector, actual, predicted)


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    assert len({item[0] for item in examples}) == len(examples)
    for item in examples:
        assert type(item) is tuple and len(item) == 4
        assert re.fullmatch("[a-z]{1,40}", item[0])
        verify(*item)
    print("Verified eight blocks on zero, all basis vectors and 192 signed inputs")


if __name__ == "__main__":
    main()
