"""Independent restricted syntax walk for the eight fixed sources."""

import ast
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def add_bound(node, previous, params, row):
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and node.value >= 0
        row[0] += node.value
    elif isinstance(node, ast.Name):
        if node.id in previous:
            row[previous.index(node.id) + 1] += 1
        else:
            row[0] += params[node.id]
    elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        add_bound(node.left, previous, params, row)
        add_bound(node.right, previous, params, row)
    else:
        assert isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult)
        assert isinstance(node.left, ast.Constant) and node.left.value > 0
        assert isinstance(node.right, ast.Name) and node.right.id in previous
        row[previous.index(node.right.id) + 1] += node.left.value


def expression(node, indices, params, source, depth=1):
    assert depth <= 24
    if isinstance(node, ast.Name) and node.id in indices:
        return ("var", indices.index(node.id)), 1
    if isinstance(node, ast.BinOp):
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        left, a = expression(node.left, indices, params, source, depth + 1)
        right, b = expression(node.right, indices, params, source, depth + 1)
        return (op, left, right), (a + b if op == "*" else max(a, b))
    if isinstance(node, ast.Name):
        value = params[node.id]
    elif isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        assert source[node.col_offset:node.end_col_offset] == "-" + str(node.operand.value)
        value = -node.operand.value
    else:
        assert isinstance(node, ast.Constant)
        value = node.value
    assert type(value) is int and abs(value) <= 10**6
    return value, 0


def argument(node, function):
    assert isinstance(node, ast.Call) and not node.keywords
    assert isinstance(node.func, ast.Name) and node.func.id == function
    arg, = node.args
    return arg


def reference(source, params):
    assert type(source) is str and source.isprintable() and source.isascii()
    assert len(source) <= 800
    source = source.strip(" ")
    stmt, = ast.parse(source).body
    assert isinstance(stmt, ast.Expr)
    gen = argument(stmt.value, "sum")
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 5
    assert len(list(ast.walk(gen.elt))) <= 63
    indices, rows = [], []
    for clause in gen.generators:
        assert not clause.ifs and not clause.is_async
        assert isinstance(clause.target, ast.Name)
        name = clause.target.id
        assert name not in params and name not in indices
        stop = argument(clause.iter, "range")
        text = source[clause.iter.col_offset:clause.iter.end_col_offset]
        assert text.count("(") == text.count(")") == 1
        row = [0] * (len(indices) + 1)
        add_bound(stop, indices, params, row)
        assert 0 <= row[0] <= 10**15
        assert all(0 <= coefficient <= 8 for coefficient in row[1:])
        rows.append(tuple(row))
        indices.append(name)
    for name in indices + list(params):
        assert name[0].isalpha() and name.isidentifier() and name.isascii()
        assert not keyword.iskeyword(name) and name not in ("sum", "range")
    used = {node.id for node in ast.walk(gen) if isinstance(node, ast.Name)}
    assert used - set(indices) - {"range"} == params.keys()
    tree, degree = expression(gen.elt, indices, params, source)
    assert degree + len(indices) <= 10
    operators = {type(n.op) for n in ast.walk(gen.elt) if isinstance(n, ast.BinOp)}
    return (tuple(rows), tree), operators


def identical(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(identical(x, y) for x, y in zip(a, b))
    return a == b


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    labels = set()
    mixed = 0
    for item in data:
        assert type(item) is tuple and len(item) == 4
        label, source, params, expected = item
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        assert type(params) is dict and all(type(v) is int for v in params.values())
        result, operators = reference(source, params)
        assert identical(result, expected), (label, result, expected)
        mixed += operators == {ast.Add, ast.Sub, ast.Mult}
    assert mixed >= 3
    print(len(labels), "exact syntax checks passed,", mixed, "with all three operators")


if __name__ == "__main__":
    main()
