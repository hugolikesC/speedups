"""Verify expression syntax, direct sums and independent hand calculations."""

import ast
import builtins
from inspect import getsource
from keyword import iskeyword
from math import prod
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


# Each label maps to its distributed term count and an independently reduced sum.
HAND = {
    # Factoring out the common sum leaves a difference minus itself.
    "vanish": (8, 0),
    # Four copies of 7 - 4, then one copy of -5 - (-2).
    "balance": (6, 4 * 3 - 3),
    # Three paths through band 2 and eight through the two copies of band 3.
    "mirror": (9, -2 * (3 + 8)),
    # The four residuals are 1, 1, -2 and 0.
    "sixth": (64, 2 + 2**6),
    # Four left matches multiply the negatives of three squared right products.
    "coupled": (5, -4 * (6**2 + 4**2 + 2**2)),
    # Both threshold groups have net weight two. The coefficient is minus one.
    "signed": (4, (-3 + 2) * 2),
    # No final row means no summands.
    "empty": (6, 0),
    # Four positive chains and twelve negative ones each have seven factors.
    "tower": (3, (4 - 12) * 10**42),
}


def direct_forms():
    """Extract the handwritten sums as syntax trees without running source strings."""
    definition, = ast.parse(getsource(cases)).body
    forms = {}
    for index, stmt in enumerate(definition.body):
        if not isinstance(stmt, ast.Expr) or not isinstance(stmt.value, ast.Yield):
            continue
        label, literal, mapping, answer = stmt.value.value.elts
        assert isinstance(label, ast.Constant) and label.value not in forms
        assert literal.id == "source" and answer.id == "expected"
        assert isinstance(mapping, ast.Dict)
        assert all(key.value == value.id for key, value in zip(mapping.keys, mapping.values))
        source, expected = definition.body[index - 2:index]
        assert isinstance(source, ast.Assign) and isinstance(expected, ast.Assign)
        assert source.targets[0].id == "source" and expected.targets[0].id == "expected"
        assert isinstance(source.value, ast.Constant) and type(source.value.value) is str
        forms[label.value] = source.value.value, ast.dump(expected.value)
    return forms


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
    return node.value.id


def arithmetic(node, rows):
    """Count arithmetic nodes, depth and terms before like terms combine."""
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
    na, da, ta = arithmetic(node.left, rows)
    nb, db, tb = arithmetic(node.right, rows)
    terms = ta * tb if isinstance(node.op, ast.Mult) else ta + tb
    return na + nb + 1, max(da, db) + 1, terms


def grammar(source, data, direct_tree):
    assert type(source) is str and source.splitlines() == [source] and len(source) <= 800
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert ast.dump(call) == direct_tree
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 8
    rows, tables = set(), set()
    for clause in gen.generators:
        assert not clause.is_async
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        assert row != table
        for name in (row, table):
            assert name.isidentifier() and name.isascii() and not name.startswith("_")
            assert not iskeyword(name) and not hasattr(builtins, name)
            assert name not in rows and name not in tables
        if clause.ifs:
            comparison, = clause.ifs
            assert rows and isinstance(comparison, ast.Compare)
            operator, = comparison.ops
            assert isinstance(operator, (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE))
            right, = comparison.comparators
            compared = {field(comparison.left), field(right)}
            assert row in compared and len(compared & rows) == 1
        rows.add(row)
        tables.add(table)
    assert data.keys() == tables
    nodes, depth, terms = arithmetic(gen.elt, rows)
    assert nodes <= 64 and depth <= 16 and terms <= 64
    return terms


def main():
    records = tuple(cases())
    assert len(records) == 8 and records == tuple(cases())
    forms = direct_forms()
    assert forms.keys() == HAND.keys()
    seen = set()
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, source, data, expected = record
        assert type(label) is str and label.isidentifier() and label.islower() and label.isascii()
        assert label not in seen and not iskeyword(label)
        seen.add(label)
        assert type(data) is dict and all(type(key) is str for key in data)
        for table in data.values():
            assert type(table) is tuple
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
        assert prod(max(1, len(t)) for t in data.values()) <= 2048
        literal, direct_tree = forms[label]
        assert source == literal
        terms = grammar(source, data, direct_tree)
        assert type(expected) is int and (terms, expected) == HAND[label], (label, terms, expected)
    assert seen == HAND.keys() and len({record[1] for record in records}) == 8
    print("All eight handwritten sums match their source trees, term counts and hand answers")


if __name__ == "__main__":
    main()
