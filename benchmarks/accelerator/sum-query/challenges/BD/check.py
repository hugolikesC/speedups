"""Check the literal queries and the handwritten sums without running text."""

import ast
import builtins
import inspect
import keyword
from math import prod
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


# Independent reductions. Each entry gives the full term count and total.
HAND = {
    # Key 3 has sixteen chains. Key 7 contributes one more chain worth -5.
    "relay": (3, 18 * 5 * 2 - 16 - 5),
    # The four B rows connect prefix sums 9, -5, 1, 11 to tails 4, 5, 4, 0.
    "switch": (4, 9 * 4 - 5 * 5 + 4),
    # The C rows at 1, 2, 2, 3 contribute 4, -17, -17, 0.
    "cutoffs": (4, 4 + 2 * (-24 + 7)),
    # The two B keys give branch totals of 92 and -26 respectively.
    "fanout": (3, (8 + 4 + 80) + (-6 - 18 - 2)),
    # Nine nondecreasing binary strings, each doubled at A, C and F.
    "stair": (1, -7 * 9 * 2**3),
    # Five left paths, four right paths. Expand the cross product by hand.
    "detour": (5, 12 * 4 - 8 * 13 + 6 * 3 - 5 * 20 + 7 * 7),
    # Key 0 includes opposite B values with equal squares. Key 1 gives -70.
    "offset": (2, 1_999_998 * (4 * 10**12 - 2) * 1_000_000 - 70),
    # The A and D key sets are disjoint along a chain of equalities.
    "broken": (3, 0),
}


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
    return node.value.id


def arithmetic(node, rows, depth=1):
    assert depth <= 16
    if isinstance(node, ast.Subscript):
        assert field(node) in rows
        return 1, 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        node = node.operand
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1
    assert isinstance(node, ast.BinOp)
    assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    size_a, a = arithmetic(node.left, rows, depth + 1)
    size_b, b = arithmetic(node.right, rows, depth + 1)
    return size_a + size_b + 1, a * b if isinstance(node.op, ast.Mult) else a + b


def grammar(node, data):
    assert isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    assert node.func.id == "sum" and not node.keywords
    gen, = node.args
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 8
    rows, tables, comparisons = set(), set(), set()
    depths = {}
    for clause in gen.generators:
        assert not clause.is_async and len(clause.ifs) <= 1
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        assert row != table
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            assert name not in rows and name not in tables
        depths[row] = 1
        if clause.ifs:
            condition, = clause.ifs
            assert isinstance(condition, ast.Compare)
            compare, = condition.ops
            assert isinstance(compare, (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE))
            comparisons.add(type(compare))
            right, = condition.comparators
            ends = {field(condition.left), field(right)}
            assert len(ends) == 2 and row in ends
            parent, = ends - {row}
            assert parent in rows
            depths[row] = depths[parent] + 1
        rows.add(row)
        tables.add(table)
    assert max(depths.values()) >= 3
    assert tables == set(data)
    size, terms = arithmetic(gen.elt, rows)
    assert size <= 64 and 1 <= terms <= 64
    return terms, comparisons


def declarations():
    # Compare the syntax of each literal with the comprehension actually run.
    function, = ast.parse(inspect.getsource(cases)).body
    assert isinstance(function, ast.FunctionDef)
    for stmt in function.body:
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Yield):
            payload = stmt.value.value
            assert isinstance(payload, ast.Tuple)
            label, source, data, direct = payload.elts
            assert isinstance(label, ast.Constant) and isinstance(source, ast.Constant)
            assert isinstance(data, ast.Dict)
            for key, value in zip(data.keys, data.values):
                assert isinstance(key, ast.Constant) and isinstance(value, ast.Name)
                assert key.value == value.id
            yield label.value, source.value, direct


def main():
    items = tuple(cases())
    assert len(items) == 8 and items == tuple(cases())
    labels, queries, operators = set(), set(), set()
    for item, (name, text, direct) in zip(items, declarations(), strict=True):
        assert type(item) is tuple and len(item) == 4
        label, source, data, expected = item
        assert type(label) is str and name == label and 1 <= len(label) <= 12
        assert label.isascii() and label.isalpha() and label.islower()
        assert label not in labels and not keyword.iskeyword(label)
        labels.add(label)
        assert type(source) is str and source == text and source not in queries
        assert 1 <= len(source) <= 800 and source.splitlines() == [source]
        queries.add(source)
        assert type(data) is dict and all(type(k) is str for k in data)
        for table in data.values():
            assert type(table) is tuple
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        assert prod(max(1, len(t)) for t in data.values()) <= 2048
        statement, = ast.parse(source).body
        assert isinstance(statement, ast.Expr)
        assert ast.dump(statement.value) == ast.dump(direct)
        terms, comparisons = grammar(statement.value, data)
        operators.update(comparisons)
        assert type(expected) is int and (terms, expected) == HAND[label]
    assert labels == set(HAND)
    assert operators == {ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE}
    print("Eight distinct queries passed grammar, shapes, syntax agreement and hand totals")


if __name__ == "__main__":
    main()
