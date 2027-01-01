"""Check the eight trees by reading syntax only."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def argument(node, name):
    assert isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    assert node.func.id == name and not node.keywords and len(node.args) == 1
    return node.args[0]


def natural(node):
    assert isinstance(node, ast.Constant) and type(node.value) is int
    assert node.value >= 0
    return node.value


def bound(stop, names, params):
    row = [0] * (len(names) + 1)
    todo = [stop]
    while todo:
        term = todo.pop()
        if isinstance(term, ast.BinOp) and isinstance(term.op, ast.Add):
            todo.extend((term.left, term.right))
        elif isinstance(term, ast.Constant):
            row[0] += natural(term)
        elif isinstance(term, ast.Name) and term.id in params:
            row[0] += params[term.id]
        else:
            scale = 1
            if isinstance(term, ast.BinOp):
                assert isinstance(term.op, ast.Mult)
                scale = natural(term.left)
                assert scale > 0
                term = term.right
            assert isinstance(term, ast.Name)
            row[1 + names.index(term.id)] += scale
    assert 0 <= row[0] <= 10**15 and all(0 <= v <= 8 for v in row[1:])
    return tuple(row)


def expression(node, names, params):
    # Return a tree, node count, depth and syntactic degree.
    if isinstance(node, ast.BinOp):
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        x, nx, hx, dx = expression(node.left, names, params)
        y, ny, hy, dy = expression(node.right, names, params)
        degree = dx + dy if op == "*" else max(dx, dy)
        return (op, x, y), 1 + nx + ny, 1 + max(hx, hy), degree
    if isinstance(node, ast.Name):
        if node.id in names:
            return ("var", names.index(node.id)), 1, 1, 1
        value = params[node.id]
    elif isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        value = -natural(node.operand)
    else:
        value = natural(node)
    assert abs(value) <= 1000000
    return value, 1, 1, 0


def reference(source, params):
    body = ast.parse(source.strip()).body
    assert len(body) == 1 and isinstance(body[0], ast.Expr)
    gen = argument(body[0].value, "sum")
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 5
    names, bounds = [], []
    for clause in gen.generators:
        assert not clause.ifs and not clause.is_async
        assert isinstance(clause.target, ast.Name)
        name = clause.target.id
        assert name not in names and name not in params and name not in ("sum", "range")
        bounds.append(bound(argument(clause.iter, "range"), names, params))
        names.append(name)
    used = {item.id for item in ast.walk(gen) if isinstance(item, ast.Name)}
    assert used - set(names) - {"range"} == set(params)
    assert all(name[0].isalpha() for name in used)
    tree, size, depth, degree = expression(gen.elt, names, params)
    assert size <= 63 and depth <= 24 and degree + len(names) <= 10
    return tuple(bounds), tree


def compare(label, supplied, derived):
    assert type(supplied) is type(derived), (label, supplied, derived)
    if type(derived) is tuple:
        assert len(supplied) == len(derived), label
        for x, y in zip(supplied, derived):
            compare(label, x, y)
    else:
        assert supplied == derived, (label, supplied, derived)


def check():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8
    labels = set()
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, source, params, expected = case
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        assert type(source) is str and source.isascii() and source.isprintable()
        assert len(source) <= 800 and "#" not in source
        assert type(params) is dict
        assert all(type(k) is str and type(v) is int for k, v in params.items())
        compare(label, expected, reference(source, params))
    print("Verified all eight cases")


if __name__ == "__main__":
    check()
