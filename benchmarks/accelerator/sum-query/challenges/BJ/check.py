"""Validate the query grammar and compare all eight hand calculations."""

import ast
import builtins
import inspect
import keyword
import sys
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def identifier(node):
    assert isinstance(node, ast.Name)
    name = node.id
    assert name.isascii() and name.isidentifier() and not name.startswith("_")
    assert not keyword.iskeyword(name) and not hasattr(builtins, name)
    return name


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value < 4
    return identifier(node.value)


def arithmetic(node, rows):
    if isinstance(node, ast.Subscript):
        assert field(node) in rows
        return 1, 1, 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return 1, 1, 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        arithmetic(node.operand, rows)
        return 2, 2, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    count, depth, terms = arithmetic(node.left, rows)
    other, height, extra = arithmetic(node.right, rows)
    distributed = terms * extra if isinstance(node.op, ast.Mult) else terms + extra
    return count + other + 1, max(depth, height) + 1, distributed


def validate(source, data, written):
    assert type(source) is str and source.splitlines() == [source] and len(source) <= 800
    tree = ast.parse(source, mode="eval").body
    assert ast.dump(tree) == ast.dump(written)
    assert isinstance(tree, ast.Call) and isinstance(tree.func, ast.Name) and tree.func.id == "sum"
    assert len(tree.args) == 1 and not tree.keywords
    gen = tree.args[0]
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 8
    tables, rows = set(), set()
    for clause in gen.generators:
        assert not clause.is_async
        table, name = identifier(clause.iter), identifier(clause.target)
        assert table != name and not {table, name} & (tables | rows)
        assert len(clause.ifs) <= 1 if rows else not clause.ifs
        for test in clause.ifs:
            assert isinstance(test, ast.Compare) and len(test.ops) == len(test.comparators) == 1
            assert isinstance(test.ops[0], (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE))
            left, right = field(test.left), field(test.comparators[0])
            assert (left == name and right in rows) or (right == name and left in rows)
        tables.add(table)
        rows.add(name)
    assert type(data) is dict and set(data) == tables
    for table in data.values():
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    assert prod(max(1, len(table)) for table in data.values()) <= 2048
    count, depth, terms = arithmetic(gen.elt, rows)
    assert count <= 64 and depth <= 16 and terms <= 64
    assert any(isinstance(n, ast.UnaryOp) for n in ast.walk(gen.elt))
    assert any(isinstance(n, ast.Sub) for n in ast.walk(gen.elt))
    return terms


def check():
    # Expected sums and term counts before collecting like terms.
    hand = {
        "rebate": (9 + 9 + 2 - 3, 3),
        "nested": (15 + 15 - 2 + 17, 3),
        "constant": (4 * (2 * 2 + 1), 3),
        "weighted": (8 + 8 + 8 + 12, 5),
        "extremes": (12 * 10**18 + 3, 5),
        "residual": (2 * (3 + 7 + 7), 7),
        "empty": (0, 4),
        "expanded": (2 - 3 + 0, 64),
    }
    body = ast.parse(inspect.getsource(cases)).body[0].body
    written = [s.value.value for s in body if isinstance(s, ast.Expr) and isinstance(s.value, ast.Yield)]
    samples = tuple(cases())
    assert len(samples) == len(written) == 8 and samples == tuple(cases())
    assert len({case[0] for case in samples}) == len({case[1] for case in samples}) == 8
    for sample, declaration in zip(samples, written):
        assert type(sample) is tuple and len(sample) == 4
        label, source, data, expected = sample
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label.isidentifier() and not keyword.iskeyword(label) and len(label) <= 16
        assert type(expected) is int and isinstance(declaration, ast.Tuple)
        literal = declaration.elts[1]
        assert isinstance(literal, ast.Constant) and literal.value == source
        terms = validate(source, data, declaration.elts[3])
        assert (expected, terms) == hand.pop(label), (label, expected, terms)
    assert not hand


if __name__ == "__main__":
    check()
    print("Eight expressions verified")
