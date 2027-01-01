"""Derive rows and formula shape from the syntax only."""

import ast
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def identifier(name):
    assert type(name) is str and name.isascii() and name.isidentifier()
    assert name[0].isalpha() and not keyword.iskeyword(name)
    assert name not in {"sum", "range"}


def reference(source, params):
    parsed = ast.parse(source.strip())
    assert len(parsed.body) == 1 and isinstance(parsed.body[0], ast.Expr)
    call = parsed.body[0].value
    assert isinstance(call, ast.Call) and call.func.id == "sum"
    assert len(call.args) == 1 and not call.keywords
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 5
    used = set()
    names = []
    rows = []
    for loop in gen.generators:
        index = loop.target.id
        identifier(index)
        assert index not in names and index not in params
        assert not loop.ifs and not loop.is_async
        assert isinstance(loop.iter, ast.Call) and loop.iter.func.id == "range"
        assert len(loop.iter.args) == 1 and not loop.iter.keywords
        remaining = [loop.iter.args[0]]
        row = [0] * (len(names) + 1)
        while remaining:
            term = remaining.pop()
            if isinstance(term, ast.BinOp) and isinstance(term.op, ast.Add):
                remaining.extend((term.left, term.right))
            elif isinstance(term, ast.Constant):
                assert type(term.value) is int and term.value >= 0
                row[0] += term.value
            elif isinstance(term, ast.Name) and term.id in params:
                used.add(term.id)
                row[0] += params[term.id]
            else:
                multiplier = 1
                if isinstance(term, ast.BinOp):
                    assert isinstance(term.op, ast.Mult) and isinstance(term.left, ast.Constant)
                    multiplier = term.left.value
                    assert type(multiplier) is int and multiplier > 0
                    term = term.right
                assert isinstance(term, ast.Name) and term.id in names
                row[names.index(term.id) + 1] += multiplier
        assert 0 <= row[0] <= 10**15 and all(0 <= v <= 8 for v in row[1:])
        rows.append(tuple(row))
        names.append(index)

    def expression(node, depth=1):
        assert depth <= 24
        if isinstance(node, ast.BinOp):
            op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
            left, dl = expression(node.left, depth + 1)
            right, dr = expression(node.right, depth + 1)
            return (op, left, right), (dl + dr if op == "*" else max(dl, dr))
        if isinstance(node, ast.Name):
            if node.id in names:
                return ("var", names.index(node.id)), 1
            used.add(node.id)
            value = params[node.id]
        elif isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            assert ast.get_source_segment(source.strip(), node) == "-" + str(node.operand.value)
            value = -node.operand.value
        else:
            assert isinstance(node, ast.Constant)
            value = node.value
        assert type(value) is int and abs(value) <= 1000000
        return value, 0

    assert len(list(ast.walk(gen.elt))) <= 63
    tree, degree = expression(gen.elt)
    assert degree + len(names) <= 10 and used == set(params)
    return tuple(rows), tree


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert type(actual) in (int, str) and actual == expected


def check():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    labels = set()
    dimensions = set()
    for example in examples:
        assert type(example) is tuple and len(example) == 4
        label, source, params, expected = example
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        assert type(source) is str and source.isascii() and source.isprintable()
        assert len(source) <= 800 and type(params) is dict
        for name, value in params.items():
            identifier(name)
            assert type(value) is int
        exact(reference(source, params), expected)
        dimensions.add(len(expected[0]))
    assert dimensions == {1, 2, 3, 4, 5}
    assert cases() == examples


if __name__ == "__main__":
    check()
