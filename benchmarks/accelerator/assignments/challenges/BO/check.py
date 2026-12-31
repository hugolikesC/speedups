"""Recover each affine row from scalar probes of the fixed syntax trees."""

import ast
import builtins
import keyword
from operator import add, mul, sub
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


OPS = {ast.Add: add, ast.Mult: mul, ast.Sub: sub}


def inspect_expr(node, names, level=1):
    assert level <= 16
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return 1, False
    if isinstance(node, ast.Name):
        assert node.id in names
        return 1, True
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        assert node.col_offset + 1 == node.operand.col_offset
        inspect_expr(node.operand, names, level+1)
        return 2, False
    assert isinstance(node, ast.BinOp) and type(node.op) in OPS
    left, varies_left = inspect_expr(node.left, names, level+1)
    right, varies_right = inspect_expr(node.right, names, level+1)
    assert not (isinstance(node.op, ast.Mult) and varies_left and varies_right)
    return 1 + left + right, varies_left or varies_right


def read_block(source, names):
    assert type(source) is str and source.isascii() and len(source) <= 1024
    assert all(ch.isalnum() or ch in "_ (),+-*=\n" for ch in source)
    lines = source.split("\n")
    statements = ast.parse(source).body
    assert 1 <= len(lines) == len(statements) <= 12
    count = 0
    block = []
    for line, stmt in zip(lines, statements):
        assert line and not line.startswith(" ") and line.count("=") == 1
        if isinstance(stmt, ast.AugAssign):
            op = type(stmt.op)
            assert op in OPS
            targets, exprs = (stmt.target,), (stmt.value,)
        else:
            assert isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
            op = None
            lhs = stmt.targets[0]
            if isinstance(lhs, ast.Tuple):
                assert isinstance(stmt.value, ast.Tuple)
                targets, exprs = lhs.elts, stmt.value.elts
                left, right = line.split("=")
                assert 2 <= len(targets) <= 10
                assert not left.startswith("(") and left.count(",") == len(targets) - 1
                # Every tuple separator must be outside any grouped expression.
                depth = separators = 0
                for ch in right:
                    if ch == "(":
                        depth += 1
                    elif ch == ")":
                        depth -= 1
                    elif ch == "," and depth == 0:
                        separators += 1
                assert separators == len(targets) - 1
            else:
                targets, exprs = (lhs,), (stmt.value,)
        assert all(isinstance(t, ast.Name) and t.id in names for t in targets)
        keys = tuple(t.id for t in targets)
        assert len(keys) == len(set(keys)) == len(exprs)
        for expr in exprs:
            size, varies = inspect_expr(expr, names)
            assert size <= 48 and not (op is ast.Mult and varies)
            count += size
        block.append((keys, exprs, op))
    assert count <= 200
    return block


def scalar(expr, state):
    if isinstance(expr, ast.Name):
        return state[expr.id]
    if isinstance(expr, ast.Constant):
        return expr.value
    if isinstance(expr, ast.UnaryOp):
        return -expr.operand.value
    return OPS[type(expr.op)](scalar(expr.left, state), scalar(expr.right, state))


def snapshots(block, names, values):
    state = dict(zip(names, values))
    trace = []
    for keys, exprs, op in block:
        outputs = tuple(scalar(expr, state) for expr in exprs)
        if op is not None:
            outputs = (OPS[op](state[keys[0]], outputs[0]),)
        state.update(zip(keys, outputs))
        trace.append(tuple(state[name] for name in names))
    return trace


def check(label, source, names, expected):
    d = len(names)
    assert type(names) is tuple and 2 <= d == len(set(names)) <= 10
    for key in names:
        assert type(key) is str and key.isidentifier() and key.isascii() and key[0].isalpha()
        assert key not in vars(builtins) and not keyword.iskeyword(key)
        assert not keyword.issoftkeyword(key)
    assert type(expected) is tuple and len(expected) == d
    for row in expected:
        assert type(row) is tuple and len(row) == d + 1 and all(type(v) is int for v in row)

    block = read_block(source, names)
    origin = snapshots(block, names, (0,) * d)
    basis = [snapshots(block, names, tuple(int(i == j) for i in range(d))) for j in range(d)]
    for step, offsets in enumerate(origin):
        matrix = tuple(tuple(col[step][i] - b for col in basis) + (b,)
                       for i, b in enumerate(offsets))
        assert all(abs(v) <= 1_000_000 for row in matrix for v in row), (label, step)
    assert matrix == expected, (label, matrix, expected)

    rng = Random(54000 + d)
    for first in (*range(-17, -1), *range(2, 18)):
        vector = (first,) + tuple(rng.randint(-17, 17) for _ in names[1:])
        final = snapshots(block, names, vector)[-1]
        predicted = tuple(sum(a*x for a, x in zip(row, vector + (1,))) for row in expected)
        assert final == predicted, (label, vector, final, predicted)
    return all(not any(row[:-1]) for row in matrix)


def main():
    items = cases()
    assert type(items) is tuple and len(items) == 8
    labels = set()
    resets = 0
    for item in items:
        assert type(item) is tuple and len(item) == 4
        label = item[0]
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels and len(label) <= 40
        labels.add(label)
        resets += check(*item)
    assert resets == 5
    print("Eight cases, five complete resets, origin and basis plus 32 mixed inputs per case")


if __name__ == "__main__":
    main()
