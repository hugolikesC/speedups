"""Check the static queries, their input shapes and separate exact answers."""

import ast
import builtins
import inspect
import keyword
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


# Each pair gives the hand result and the term count before combining like terms.
ANSWERS = {
    "flatcredit": (-3 * 10**24, 1),            # Three credits including the duplicate
    "carry": (3 * 10**24 + 1, 2),             # Three fees, exactly one nonzero
    "nearzero": (-1, 5),                      # The two matching entries cancel except for -1
    "branches": (2 * 64 * 10**42, 64),       # Two nonzero products, six factors of magnitude 2 million
    "residual": (-(9 + 16 + 9 + 1), 5),      # (x + y)(x - y) - x squared
    "wideproduct": (-2 * 10**84, 1),         # Column totals give 2 million and seven signed millions
    "cutoff": (9 * (10**24 - 1), 8),         # Spreads sum to -3 + 6 + 6
    "emptytail": (0, 2),                     # No final row
}


def identifier(node):
    assert isinstance(node, ast.Name)
    name = node.id
    assert name.isascii() and name.isidentifier() and not name.startswith("_")
    assert not keyword.iskeyword(name) and not hasattr(builtins, name)
    return name


def field_owner(node):
    assert isinstance(node, ast.Subscript)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value <= 3
    return identifier(node.value)


def arithmetic(node, rows):
    """Count nodes, depth and expanded terms directly from syntax."""
    if isinstance(node, ast.Subscript):
        assert field_owner(node) in rows
        return 1, 1, 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return 1, 1, 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        arithmetic(node.operand, rows)
        return 2, 2, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    ln, ld, lt = arithmetic(node.left, rows)
    rn, rd, rt = arithmetic(node.right, rows)
    terms = lt * rt if isinstance(node.op, ast.Mult) else lt + rt
    return ln + rn + 1, max(ld, rd) + 1, terms


def grammar(call, data):
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords and len(call.args) == 1
    expr = call.args[0]
    assert isinstance(expr, ast.GeneratorExp) and 1 <= len(expr.generators) <= 8
    rows, tables = set(), set()
    for clause in expr.generators:
        assert not clause.is_async and len(clause.ifs) <= 1
        row, table = identifier(clause.target), identifier(clause.iter)
        assert row != table and {row, table}.isdisjoint(rows | tables)
        if clause.ifs:
            test = clause.ifs[0]
            assert isinstance(test, ast.Compare) and len(test.ops) == len(test.comparators) == 1
            assert isinstance(test.ops[0], (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE))
            left, right = field_owner(test.left), field_owner(test.comparators[0])
            assert (left == row and right in rows) or (right == row and left in rows)
        rows.add(row)
        tables.add(table)
    assert type(data) is dict and set(data) == tables
    volume = 1
    for name, table in data.items():
        assert type(name) is str and type(table) is tuple
        volume *= max(1, len(table))
        for record in table:
            assert type(record) is tuple and len(record) == 4
            assert all(type(v) is int and abs(v) <= 1000000 for v in record)
    assert volume <= 2048
    nodes, depth, terms = arithmetic(expr.elt, rows)
    assert nodes <= 64 and depth <= 16 and terms <= 64
    return terms


def main():
    samples = tuple(cases())
    assert len(samples) == 8 and samples == tuple(cases())
    function = ast.parse(inspect.getsource(cases)).body[0]
    literals = [s.value.value for s in function.body
                if isinstance(s, ast.Expr) and isinstance(s.value, ast.Yield)]
    assert len(literals) == len(samples)
    labels, sources = set(), set()
    for item, literal in zip(samples, literals):
        assert type(item) is tuple and len(item) == 4
        label, source, data, expected = item
        assert type(label) is str and label.isascii() and label.isidentifier() and label.islower()
        assert label in ANSWERS and label not in labels
        labels.add(label)
        assert type(source) is str and source.splitlines() == [source] and len(source) <= 800
        assert source not in sources
        sources.add(source)
        assert isinstance(literal, ast.Tuple) and len(literal.elts) == 4
        assert isinstance(literal.elts[1], ast.Constant) and literal.elts[1].value == source
        parsed = ast.parse(source)
        assert len(parsed.body) == 1 and isinstance(parsed.body[0], ast.Expr)
        call = parsed.body[0].value
        assert ast.dump(call) == ast.dump(literal.elts[3]), label
        terms = grammar(call, data)
        assert type(expected) is int and (expected, terms) == ANSWERS[label], label
    assert labels == set(ANSWERS)


if __name__ == "__main__":
    main()
