"""Validate the eight literals and their handwritten counterparts without executing text."""

import ast
import builtins
import keyword
from math import prod
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stress import cases


def identifier(name):
    assert type(name) is str and name.isascii() and name.isidentifier()
    assert not name.startswith("_") and not keyword.iskeyword(name)
    assert name not in vars(builtins)


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value <= 3
    return node.value.id


def size(node, rows):
    """Count arithmetic nodes, depth and distributed terms."""
    if isinstance(node, ast.BinOp):
        assert type(node.op) in (ast.Add, ast.Sub, ast.Mult)
        nl, dl, tl = size(node.left, rows)
        nr, dr, tr = size(node.right, rows)
        terms = tl * tr if isinstance(node.op, ast.Mult) else tl + tr
        return nl + nr + 1, max(dl, dr) + 1, terms
    if isinstance(node, ast.Subscript):
        assert field(node) in rows
    else:
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            node = node.operand
        assert isinstance(node, ast.Constant) and type(node.value) is int
        assert abs(node.value) <= 1_000_000
    return 1, 1, 1


def verify(call, data):
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords
    expr, = call.args
    assert isinstance(expr, ast.GeneratorExp) and 1 <= len(expr.generators) <= 8
    names, rows, tables = set(), [], []
    distant = []
    for clause in expr.generators:
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        for name in (row, table):
            identifier(name)
            assert name not in names
            names.add(name)
        assert not clause.is_async and len(clause.ifs) <= (1 if rows else 0)
        if clause.ifs:
            test, = clause.ifs
            assert isinstance(test, ast.Compare)
            op, = test.ops
            assert type(op) in (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE)
            right, = test.comparators
            first, second = field(test.left), field(right)
            parent = second if first == row else first
            assert row in (first, second) and parent in rows
            if parent != rows[-1]:
                distant.append(type(op))
        rows.append(row)
        tables.append(table)
    assert distant and type(data) is dict and set(tables) == set(data)
    for key, table in data.items():
        assert type(key) is str and type(table) is tuple
        for record in table:
            assert type(record) is tuple and len(record) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in record)
    assert prod(max(1, len(t)) for t in data.values()) <= 2048
    nodes, depth, terms = size(expr.elt, rows)
    assert nodes <= 64 and depth <= 16 and terms <= 64
    return distant


def main():
    # Independently group the small contributions by their earlier row.
    hand = {
        "lookup": (4 * 10 - 3 * 4) * (2 - 1),
        "strict": (1 - 4) * (4 + 5) + 1 * 2,
        "exclude": (2 + 3 + 3 + 3 + 3) * 3,
        "crossed": (8 + 2) * (3 + 2),
        "branch": (5 + 3 + 1) * 2 + (3 + 1) * 4,
        "distant": -2 * 10**24 * (2 - 1) * 2,
        "blocked": 0,
        "empty": 0,
    }
    script = ast.parse((HERE / "stress.py").read_text(encoding="utf-8"))
    fn, = [s for s in script.body if isinstance(s, ast.FunctionDef) and s.name == "cases"]
    declarations = [s.value.value for s in fn.body
                    if isinstance(s, ast.Expr) and isinstance(s.value, ast.Yield)]
    batch = list(cases())
    assert len(batch) == len(declarations) == 8 and batch == list(cases())
    labels, comparisons = set(), set()
    for case, declaration in zip(batch, declarations):
        assert type(case) is tuple and len(case) == 4
        label, source, data, answer = case
        identifier(label)
        assert label.islower() and len(label) <= 16 and label not in labels
        labels.add(label)
        assert type(source) is str and len(source) <= 800 and source.splitlines() == [source]
        assert isinstance(declaration, ast.Tuple)
        tag, literal, _, direct = declaration.elts
        assert isinstance(tag, ast.Constant) and tag.value == label
        assert isinstance(literal, ast.Constant) and literal.value == source
        stmt, = ast.parse(source).body
        assert isinstance(stmt, ast.Expr) and ast.dump(stmt.value) == ast.dump(direct)
        comparisons.update(verify(stmt.value, data))
        assert type(answer) is int and answer == hand[label], label
    assert labels == set(hand)
    assert comparisons == {ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE}
    print("Checked eight cases and all six non-adjacent comparisons.")


if __name__ == "__main__":
    main()
