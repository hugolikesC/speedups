"""Check the eight records, including the expressions and hand totals."""

import ast
import builtins
import inspect
import keyword
import sys
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


# Count each duplicate separately. Group contributions by parent row.
HAND = {
    "crossed": -12 + 10 + 4,
    "edges": 1 * 2 * 2 * 3 + 2 * 3 * 1 * 1,
    "holes": 2 * 12 + 11 + 84,
    "interleaved": 9 * 36 + 36 - 27,
    # The two components vary independently.
    "islands": (3 + 6 - 4) * (-1 - 2 + 7),
    "vacant": 0,     # No choices in C.
    "disjoint": 0,   # Each row of P fails exactly one equality.
    # Only the first parent contributes. F and G supply sums of 6 and 15.
    "wide": 1000000 * -999999 * 6 * 15 * 5 * 1999999,
}


def name(node):
    assert isinstance(node, ast.Name)
    value = node.id
    assert value.isascii() and value.isidentifier() and not value.startswith("_")
    assert not keyword.iskeyword(value) and value not in vars(builtins)
    return value


def field(node):
    assert isinstance(node, ast.Subscript)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value <= 3
    return name(node.value), node.slice.value


def arithmetic(node, rows):
    """Return node count, depth and number of expanded terms."""
    if isinstance(node, ast.Subscript):
        assert field(node)[0] in rows
        return 1, 1, 1
    if isinstance(node, ast.BinOp):
        assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
        nl, dl, tl = arithmetic(node.left, rows)
        nr, dr, tr = arithmetic(node.right, rows)
        terms = tl * tr if isinstance(node.op, ast.Mult) else tl + tr
        return 1 + nl + nr, 1 + max(dl, dr), terms
    size = 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        node = node.operand
        size += 1
    assert isinstance(node, ast.Constant) and type(node.value) is int
    assert 0 <= node.value <= 1000000
    return size, size, 1


def check_expression(call, data):
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and len(call.args) == 1 and not call.keywords
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 8
    rows, tables, columns = set(), set(), {}
    for clause in gen.generators:
        row, table = name(clause.target), name(clause.iter)
        assert row != table and {row, table}.isdisjoint(rows | tables)
        assert not clause.is_async and len(clause.ifs) <= 1
        if clause.ifs:
            test = clause.ifs[0]
            assert isinstance(test, ast.Compare)
            assert len(test.ops) == len(test.comparators) == 1
            assert isinstance(test.ops[0], (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE))
            left, right = field(test.left), field(test.comparators[0])
            if right[0] == row:
                left, right = right, left
            assert left[0] == row and right[0] in rows
            columns.setdefault(right[0], set()).add(right[1])
        rows.add(row)
        tables.add(table)
    assert tables == set(data)
    assert any(len(indices) >= 2 for indices in columns.values())
    nodes, depth, terms = arithmetic(gen.elt, rows)
    assert nodes <= 64 and depth <= 16 and 1 <= terms <= 64
    return terms


def check_tables(data):
    assert type(data) is dict
    assert prod(max(1, len(t)) for t in data.values()) <= 2048
    for key, table in data.items():
        assert type(key) is str and type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)


def main():
    records = tuple(cases())
    assert records == tuple(cases())
    body = ast.parse(inspect.getsource(cases)).body[0].body
    literals = [s.value.value for s in body if isinstance(s, ast.Expr) and isinstance(s.value, ast.Yield)]
    assert len(literals) == len(records) == 8
    seen, sources = set(), set()
    for record, literal in zip(records, literals):
        assert type(record) is tuple and len(record) == 4
        label, source, data, expected = record
        assert type(label) is str and label.isascii() and label.isidentifier() and label.islower()
        assert label not in seen and not keyword.iskeyword(label)
        assert type(source) is str and source.splitlines() == [source] and len(source) <= 800
        assert source not in sources
        seen.add(label)
        sources.add(source)
        check_tables(data)
        assert isinstance(literal, ast.Tuple) and len(literal.elts) == 4
        tag, text, bindings, direct = literal.elts
        assert isinstance(tag, ast.Constant) and tag.value == label
        assert isinstance(text, ast.Constant) and text.value == source
        assert isinstance(bindings, ast.Dict)
        assert all(k.value == name(v) for k, v in zip(bindings.keys, bindings.values))
        parsed = ast.parse(source, mode="eval").body
        assert ast.dump(parsed) == ast.dump(direct)
        terms = check_expression(parsed, data)
        if label == "wide":
            assert terms == 64
        assert type(expected) is int and expected == HAND[label], (label, expected)
    assert seen == HAND.keys()


if __name__ == "__main__":
    main()
