"""Check the fixed cases by inspecting syntax without running any sum."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def argument(node, name):
    assert isinstance(node, ast.Call) and not node.keywords
    assert isinstance(node.func, ast.Name) and node.func.id == name
    arg, = node.args
    return arg


def decimal(node):
    assert isinstance(node, ast.Constant)
    assert type(node.value) is int and node.value >= 0
    return node.value


def bound(stop, slots, params):
    result = [0] * (len(slots) + 1)
    terms = [stop]
    while terms:
        term = terms.pop()
        if isinstance(term, ast.Name):
            if term.id in slots:
                result[slots[term.id] + 1] += 1
            else:
                result[0] += params[term.id]
        elif isinstance(term, ast.Constant):
            result[0] += decimal(term)
        elif isinstance(term, ast.BinOp) and isinstance(term.op, ast.Add):
            terms.extend((term.left, term.right))
        else:
            assert isinstance(term, ast.BinOp) and isinstance(term.op, ast.Mult)
            assert isinstance(term.right, ast.Name)
            scale = decimal(term.left)
            assert 1 <= scale <= 8
            result[slots[term.right.id] + 1] += scale
    assert 0 <= result[0] <= 10**15 and all(0 <= v <= 8 for v in result[1:])
    return tuple(result)


def tree(node, slots, params, depth=1):
    assert depth <= 24
    if isinstance(node, ast.BinOp):
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        left, dl, nl = tree(node.left, slots, params, depth + 1)
        right, dr, nr = tree(node.right, slots, params, depth + 1)
        degree = dl + dr if op == "*" else max(dl, dr)
        return (op, left, right), degree, nl + nr + 1
    if isinstance(node, ast.Name):
        if node.id in slots:
            return ("var", slots[node.id]), 1, 1
        value = params[node.id]
    elif isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        assert node.operand.col_offset == node.col_offset + 1
        value = -decimal(node.operand)
    else:
        value = decimal(node)
    assert abs(value) <= 1_000_000
    return value, 0, 1


def reference(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 800
    assert type(params) is dict and all(type(v) is int for v in params.values())
    text = source.strip(" ")
    stmt, = ast.parse(text).body
    assert isinstance(stmt, ast.Expr)
    generator = argument(stmt.value, "sum")
    assert isinstance(generator, ast.GeneratorExp)
    size = len(generator.generators)
    assert 1 <= size <= 5
    assert text.count(" for ") == text.count(" in ") == size
    slots, bounds = {}, []
    for loop in generator.generators:
        assert not loop.ifs and not loop.is_async and isinstance(loop.target, ast.Name)
        name = loop.target.id
        assert name not in slots and name not in params and name not in ("sum", "range")
        stop = argument(loop.iter, "range")
        call = text[loop.iter.col_offset:loop.iter.end_col_offset]
        assert call.count("(") == call.count(")") == 1
        bounds.append(bound(stop, slots, params))
        slots[name] = len(slots)
    used = {node.id for node in ast.walk(stmt) if isinstance(node, ast.Name)}
    assert all(name[0].isalpha() for name in used)
    assert used - set(slots) - {"sum", "range"} == set(params)
    for node in ast.walk(stmt):
        if isinstance(node, ast.Constant):
            assert text[node.col_offset:node.end_col_offset] == str(decimal(node))
    expression, degree, nodes = tree(generator.elt, slots, params)
    assert degree + size <= 10 and nodes <= 63
    return tuple(bounds), expression


def compare(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for left, right in zip(actual, expected):
            compare(left, right)
    else:
        assert actual == expected, (actual, expected)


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
        compare(reference(source, params), expected)
    assert max(len(case[1]) for case in batch) == 800


if __name__ == "__main__":
    check()
