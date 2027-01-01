"""Recover the expected data from syntax alone, without running a sum."""

import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def bound(node, indices, params, row):
    if isinstance(node, ast.BinOp):
        if isinstance(node.op, ast.Add):
            bound(node.left, indices, params, row)
            bound(node.right, indices, params, row)
        else:
            assert isinstance(node.op, ast.Mult)
            assert isinstance(node.left, ast.Constant) and node.left.value > 0
            assert isinstance(node.right, ast.Name)
            row[indices[node.right.id] + 1] += node.left.value
    elif isinstance(node, ast.Constant):
        assert type(node.value) is int and node.value >= 0
        row[0] += node.value
    else:
        assert isinstance(node, ast.Name)
        if node.id in indices:
            row[indices[node.id] + 1] += 1
        else:
            row[0] += params[node.id]


def expression(node, indices, params):
    # Return syntax, node count, depth and an upper bound on degree.
    if isinstance(node, ast.BinOp):
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        a, na, ha, da = expression(node.left, indices, params)
        b, nb, hb, db = expression(node.right, indices, params)
        degree = da + db if op == "*" else max(da, db)
        return (op, a, b), 1 + na + nb, 1 + max(ha, hb), degree
    if isinstance(node, ast.Name):
        if node.id in indices:
            return ("var", indices[node.id]), 1, 1, 1
        value = params[node.id]
    elif isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        value = -node.operand.value
    else:
        assert isinstance(node, ast.Constant)
        value = node.value
    assert type(value) is int and abs(value) <= 1_000_000
    return value, 1, 1, 0


def reference(source, params):
    parsed = ast.parse(source.strip())
    assert len(parsed.body) == 1 and isinstance(parsed.body[0], ast.Expr)
    call = parsed.body[0].value
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 5
    rows, indices = [], {}
    for i, clause in enumerate(gen.generators):
        assert not clause.ifs and not clause.is_async
        name = clause.target.id
        assert name not in indices and name not in params
        span = clause.iter
        assert isinstance(span, ast.Call) and span.func.id == "range" and not span.keywords
        stop, = span.args
        row = [0] * (i + 1)
        bound(stop, indices, params, row)
        assert 0 <= row[0] <= 10**15 and all(0 <= x <= 8 for x in row[1:])
        rows.append(tuple(row))
        indices[name] = i
    names = {n.id for n in ast.walk(gen) if isinstance(n, ast.Name)}
    assert names - indices.keys() - {"range"} == params.keys()
    tree, size, depth, degree = expression(gen.elt, indices, params)
    assert size <= 63 and depth <= 24 and degree + len(rows) <= 10
    return (tuple(rows), tree), size


def same(a, b):
    assert type(a) is type(b)
    if type(b) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            same(x, y)
    else:
        assert a == b, (a, b)


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    seen = set()
    for case in data:
        assert type(case) is tuple
        label, source, params, expected = case
        assert label.isascii() and label.isalpha() and label.islower() and label not in seen
        seen.add(label)
        assert type(source) is str and source.isascii() and source.isprintable()
        assert len(source) <= 800
        assert type(params) is dict and all(type(x) is int for x in params.values())
        result, size = reference(source, params)
        same(expected, result)
        if label == "maximum":
            assert (len(source), size) == (800, 63)
    print("All eight cases agree with the syntax reference.")


if __name__ == "__main__":
    main()
