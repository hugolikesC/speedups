"""Inspect syntax trees without running any supplied expression."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def literal(node, text):
    assert isinstance(node, ast.Constant) and type(node.value) is int
    assert node.value >= 0 and ast.get_source_segment(text, node) == str(node.value)
    return node.value


def bound(call, slots, params, text):
    assert isinstance(call, ast.Call) and not call.keywords and call.func.id == "range"
    raw = ast.get_source_segment(text, call)
    assert raw.count("(") == raw.count(")") == 1
    stop, = call.args
    pending = [stop]
    row = [0] * (len(slots) + 1)
    while pending:
        term = pending.pop()
        if isinstance(term, ast.BinOp) and isinstance(term.op, ast.Add):
            pending.extend((term.right, term.left))
        elif isinstance(term, ast.BinOp) and isinstance(term.op, ast.Mult):
            factor = literal(term.left, text)
            assert factor > 0 and isinstance(term.right, ast.Name)
            row[slots[term.right.id] + 1] += factor
        elif isinstance(term, ast.Name):
            if term.id in params:
                row[0] += params[term.id]
            else:
                row[slots[term.id] + 1] += 1
        else:
            row[0] += literal(term, text)
    assert 0 <= row[0] <= 10**15
    assert all(0 <= coefficient <= 8 for coefficient in row[1:])
    return tuple(row)


def formula(node, slots, params, text):
    if isinstance(node, ast.BinOp):
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        left = formula(node.left, slots, params, text)
        right = formula(node.right, slots, params, text)
        return op, left, right
    if isinstance(node, ast.Name):
        if node.id in slots:
            return "var", slots[node.id]
        value = params[node.id]
    elif isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        magnitude = literal(node.operand, text)
        assert ast.get_source_segment(text, node) == "-" + str(magnitude)
        value = -magnitude
    else:
        value = literal(node, text)
    assert abs(value) <= 10**6
    return value


def reference(source, params):
    text = source.strip()
    statement, = ast.parse(text).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert isinstance(call, ast.Call) and not call.keywords and call.func.id == "sum"
    generator, = call.args
    assert isinstance(generator, ast.GeneratorExp)
    loops = generator.generators
    assert 1 <= len(loops) <= 5
    assert source.count(" for ") == source.count(" in ") == len(loops)
    slots, rows = {}, []
    for clause in loops:
        assert not clause.ifs and not clause.is_async
        assert isinstance(clause.target, ast.Name)
        name = clause.target.id
        assert name not in slots and name not in params
        rows.append(bound(clause.iter, slots, params, text))
        slots[name] = len(slots)
    for name in (*slots, *params):
        assert name.isidentifier() and name[0].isalpha() and name not in ("sum", "range")
    used = {node.id for node in ast.walk(generator) if isinstance(node, ast.Name)}
    assert used - set(slots) - {"range"} == set(params)
    return tuple(rows), formula(generator.elt, slots, params, text)


def shape(tree):
    if type(tree) is int:
        return 1, 1, 0
    assert type(tree) is tuple and type(tree[0]) is str
    if tree[0] == "var":
        assert len(tree) == 2 and type(tree[1]) is int
        return 1, 1, 1
    assert len(tree) == 3 and tree[0] in ("+", "-", "*")
    na, da, pa = shape(tree[1])
    nb, db, pb = shape(tree[2])
    degree = pa + pb if tree[0] == "*" else max(pa, pb)
    return 1 + na + nb, 1 + max(da, db), degree


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    labels, widths = set(), set()
    outer_spaces = range_spaces = 0
    twins = []
    for example in examples:
        assert type(example) is tuple and len(example) == 4
        label, source, params, expected = example
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 24 and label not in labels
        labels.add(label)
        assert type(source) is str and source.isascii() and source.isprintable()
        assert len(source) <= 800 and "#" not in source
        assert type(params) is dict and all(type(v) is int for v in params.values())
        actual = reference(source, params)
        assert actual == expected, (label, actual, expected)
        assert type(expected) is tuple and type(expected[0]) is tuple
        rows, tree = expected
        for i, row in enumerate(rows):
            assert type(row) is tuple and len(row) == i + 1
            assert all(type(k) is int for k in row)
        nodes, depth, degree = shape(tree)
        assert nodes <= 63 and depth <= 24 and degree + len(rows) <= 10
        widths.add(len(rows))
        outer_spaces += source.lstrip().startswith("sum ")
        range_spaces += " range " in source
        if label in ("staggered", "compact"):
            twins.append((source.replace(" ", ""), params, actual))
    assert len(twins) == 2 and twins[0] == twins[1]
    assert widths == {1, 2, 3, 4, 5} and min(outer_spaces, range_spaces) >= 3
    assert max(len(example[1]) for example in examples) == 800
    print("All eight expected representations match the independent syntax reader.")


if __name__ == "__main__":
    main()
