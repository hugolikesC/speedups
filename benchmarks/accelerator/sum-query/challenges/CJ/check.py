"""Check static syntax against handwritten comprehensions and exact hand totals."""

import ast
import builtins
import keyword
from math import prod
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stress import cases


# Group equal keys first. Independent branches then supply separate factors.
HAND = {
    "inclusive": 2 * (5 + 10) * (3 - 1 - 1) - 4 * 3,
    "strict": -14 + 2 * (-4 + 16),
    "bracket": 2 * 2 * (10 - 4) - (12 - 7),
    "squares": 2 * 2 * (11 + 19) * (2 - 1) - 1,
    "extremes": -7 * (2 * 3 + 2 * 2),
    "twokeys": 2 * 3 * (-1 + 6) - 2 * (-1 - 4),
    "hollow": 0,  # Only node 1 has a cap. Its only smaller link has no badge.
    "fanout": (2 * 3) * (1 + 8) * (-4 + 3) * (5 + 8),
}


def static_pairs():
    tree = ast.parse((HERE / "stress.py").read_text(encoding="utf-8"))
    fn, = [s for s in tree.body if isinstance(s, ast.FunctionDef) and s.name == "cases"]
    literals = []
    expressions = []
    for statement in fn.body:
        if isinstance(statement, ast.Assign):
            name = statement.targets[0].id
            if name == "source":
                assert isinstance(statement.value, ast.Constant)
                literals.append(statement.value.value)
            elif name == "expected":
                expressions.append(statement.value)
    assert len(literals) == len(expressions) == 8
    return tuple(zip(literals, expressions))


def identifier(node):
    assert isinstance(node, ast.Name)
    name = node.id
    assert name.isascii() and name.isidentifier() and not name.startswith("_")
    assert not keyword.iskeyword(name) and not hasattr(builtins, name)
    return name


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant)
    k = node.slice.value
    assert type(k) is int and 0 <= k < 4
    return identifier(node.value), k


def arithmetic(node, rows):
    if isinstance(node, ast.Subscript):
        assert field(node)[0] in rows
        return 1, 1, 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return 1, 1, 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        arithmetic(node.operand, rows)
        return 2, 2, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, d, p = arithmetic(node.left, rows)
    b, e, q = arithmetic(node.right, rows)
    return 1 + a + b, 1 + max(d, e), p * q if isinstance(node.op, ast.Mult) else p + q


def validate(source, data, pair):
    literal, handwritten = pair
    assert type(source) is str and source == literal
    assert len(source) <= 800 and source.splitlines() == [source]
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    query = statement.value
    assert ast.dump(query) == ast.dump(handwritten)
    assert isinstance(query, ast.Call) and isinstance(query.func, ast.Name)
    assert query.func.id == "sum" and not query.keywords
    gen, = query.args
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 8

    rows, tables = set(), set()
    equality, threshold = set(), set()
    for clause in gen.generators:
        row, table = identifier(clause.target), identifier(clause.iter)
        assert row not in rows and table not in tables
        assert not clause.is_async and len(clause.ifs) <= int(bool(rows))
        if clause.ifs:
            test, = clause.ifs
            assert isinstance(test, ast.Compare)
            op, = test.ops
            other, = test.comparators
            a, b = field(test.left), field(other)
            assert (a[0] == row and b[0] in rows) or (b[0] == row and a[0] in rows)
            if isinstance(op, ast.Eq):
                equality.update((a, b))
            elif isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)):
                threshold.update((a, b))
            else:
                assert isinstance(op, ast.NotEq)
        rows.add(row)
        tables.add(table)
    assert rows.isdisjoint(tables) and equality.intersection(threshold)
    nodes, depth, terms = arithmetic(gen.elt, rows)
    assert nodes <= 64 and depth <= 16 and 1 <= terms <= 64

    assert type(data) is dict and set(data) == tables
    for name, table in data.items():
        assert type(name) is str and type(table) is tuple
        for record in table:
            assert type(record) is tuple and len(record) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in record)
    assert prod(max(1, len(t)) for t in data.values()) <= 2048
    return terms


def main():
    entries = tuple(cases())
    assert len(entries) == 8 and entries == tuple(cases())
    seen, texts = set(), set()
    for entry, pair in zip(entries, static_pairs()):
        assert type(entry) is tuple and len(entry) == 4
        label, source, data, expected = entry
        assert type(label) is str and 1 <= len(label) <= 12
        assert label.isascii() and label.isalpha() and label.islower()
        assert not keyword.iskeyword(label) and label not in seen and source not in texts
        seen.add(label)
        texts.add(source)
        terms = validate(source, data, pair)
        if label == "fanout":
            assert terms == 64
        assert type(expected) is int and expected == HAND[label], (label, expected, HAND[label])
    assert seen == set(HAND)
    print("Eight distinct shared-key expressions match their syntax and hand totals")


if __name__ == "__main__":
    main()
