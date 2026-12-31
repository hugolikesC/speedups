"""Check the fixed examples with a numeric walk over a restricted syntax tree."""

import ast
import builtins
import keyword
from itertools import product
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def operation(op, left, right):
    x, fixed_x = left
    y, fixed_y = right
    if isinstance(op, ast.Add):
        value = x + y
    elif isinstance(op, ast.Sub):
        value = x - y
    elif isinstance(op, ast.Mult):
        assert fixed_x or fixed_y
        value = x * y
    else:
        raise ValueError("unsupported operation")
    return value, fixed_x and fixed_y


def number(node, before, depth=1):
    assert depth <= 16
    if isinstance(node, ast.Name):
        return before[node.id], False
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return node.value, True
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -number(node.operand, before, depth + 1)[0], True
    if isinstance(node, ast.BinOp):
        left = number(node.left, before, depth + 1)
        right = number(node.right, before, depth + 1)
        return operation(node.op, left, right)
    raise ValueError("unsupported expression")


def read_block(source, names):
    assert type(source) is str and 1 <= len(source) <= 1024
    assert re.fullmatch(r"[a-zA-Z0-9_ (),+*=\n-]+", source)
    lines = source.split("\n")
    assert 1 <= len(lines) <= 12
    assert all(line and not line.startswith((" ", "(")) for line in lines)
    tree = ast.parse(source)
    assert len(list(ast.walk(tree))) <= 200
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant):
            assert ast.get_source_segment(source, node) == str(node.value)
    plan = []
    for line, stmt in zip(lines, tree.body, strict=True):
        op = None
        if isinstance(stmt, ast.AugAssign):
            targets, exprs, op = [stmt.target], [stmt.value], stmt.op
        elif isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            target = stmt.targets[0]
            if isinstance(target, ast.Tuple):
                assert isinstance(stmt.value, ast.Tuple)
                lhs, rhs = (part.strip() for part in line.split("="))
                assert not lhs.endswith(",") and not rhs.endswith(",")
                assert not (rhs.startswith("(") and rhs.endswith(")"))
                targets, exprs = target.elts, stmt.value.elts
                assert 2 <= len(targets) <= 10
            else:
                targets, exprs = [target], [stmt.value]
        else:
            raise ValueError("unsupported statement")
        assert all(isinstance(t, ast.Name) and t.id in names for t in targets)
        ids = tuple(t.id for t in targets)
        assert len(set(ids)) == len(ids) == len(exprs)
        assert all(len(list(ast.walk(expr))) <= 48 for expr in exprs)
        plan.append((ids, exprs, op))
    return plan


def trace(plan, names, vector):
    state = dict(zip(names, vector, strict=True))
    history = []
    for targets, expressions, op in plan:
        pending = {}
        for name, expr in zip(targets, expressions, strict=True):
            rhs = number(expr, state)
            if op is not None:
                rhs = operation(op, (state[name], False), rhs)
            pending[name] = rhs[0]
        state.update(pending)
        history.append(tuple(state[name] for name in names))
    return history


def check_case(label, source, names, expected):
    assert type(label) is str and re.fullmatch("[a-z]{1,40}", label)
    n = len(names)
    assert type(names) is tuple and 2 <= n <= 10 and len(set(names)) == n
    for name in names:
        assert type(name) is str and re.fullmatch("[A-Za-z][A-Za-z0-9_]*", name)
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert not hasattr(builtins, name)
    assert type(expected) is tuple and len(expected) == n
    for row in expected:
        assert type(row) is tuple and len(row) == n + 1
        assert all(type(item) is int for item in row)

    plan = read_block(source, names)
    origin = trace(plan, names, (0,) * n)
    axes = [
        trace(plan, names, tuple(int(i == j) for i in range(n)))
        for j in range(n)
    ]
    # The origin supplies the offset. Each basis vector adds one column.
    for step, offsets in enumerate(origin):
        rows = tuple(
            tuple(axis[step][i] - offset for axis in axes) + (offset,)
            for i, offset in enumerate(offsets)
        )
        assert all(abs(x) <= 1_000_000 for row in rows for x in row), (label, step)
    assert rows == expected, (label, rows, expected)

    # Both first coordinates are nonzero, so these 36 inputs are distinct
    # from the origin and every standard basis vector.
    for a, b in product((-3, -2, -1, 1, 2, 3), repeat=2):
        vector = (a, b) + tuple(
            (a * i * i + b * (i + 1) + a * b * (i + 2) + 8) % 17 - 8
            for i in range(2, n)
        )
        observed = trace(plan, names, vector)[-1]
        predicted = tuple(
            row[-1] + sum(c * x for c, x in zip(row[:-1], vector, strict=True))
            for row in expected
        )
        assert observed == predicted, (label, vector, observed, predicted)


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    assert all(type(example) is tuple and len(example) == 4 for example in examples)
    assert len({example[0] for example in examples}) == 8
    for example in examples:
        check_case(*example)
    print("8 cases passed with the origin, every basis vector and 36 additional inputs each")


if __name__ == "__main__":
    main()
