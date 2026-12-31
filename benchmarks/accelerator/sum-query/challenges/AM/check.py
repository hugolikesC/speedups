"""Check static syntax, table bounds and separately derived integer answers."""

import ast
import builtins
from keyword import iskeyword
from math import prod
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


# Each entry gives the fully distributed term count and a hand calculation.
# The rebate has 2*(2+3)+3 qualifying triples and three quarters.
# The wide constant contributes minus two times ten to the 24th per pair.
# In balanced, April contributes -1-1-1+3+0 across its five rows.
ANSWERS = {
    "copies": (1, 5),
    "free": (1, 0),
    "void": (1, 0),
    "rebate": (1, -7 * 13 * 3),
    "wide": (4, -2 * 10**24 * (3 + 3 + 3 + 2)),
    "annulled": (4, 2 * 4 - 2 * 8 + 4 * 6),
    "folded": (7, 4 * 3),
    "balanced": (64, 0),
}


def identifier(name):
    assert name.isascii() and name.isidentifier() and not name.startswith("_")
    assert not iskeyword(name) and not hasattr(builtins, name)


def integer(value):
    return type(value) is int and -1_000_000 <= value <= 1_000_000


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value < 4
    return node.value.id


def arithmetic(node, rows):
    if isinstance(node, ast.Constant):
        assert integer(node.value)
        return 1, 1, 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        assert integer(node.operand.value)
        return 2, 2, 1
    if isinstance(node, ast.Subscript):
        assert field(node) in rows
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    n, d, t = arithmetic(node.left, rows)
    m, e, u = arithmetic(node.right, rows)
    return n + m + 1, max(d, e) + 1, t * u if isinstance(node.op, ast.Mult) else t + u


def validate_source(source, data, direct):
    assert type(source) is str and 0 < len(source) <= 800
    assert source.splitlines() == [source]
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert ast.dump(call) == ast.dump(direct)
    assert isinstance(call, ast.Call) and not call.keywords
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    comp, = call.args
    assert isinstance(comp, ast.GeneratorExp) and 1 <= len(comp.generators) <= 8
    rows, tables = set(), set()
    for i, clause in enumerate(comp.generators):
        assert not clause.is_async and len(clause.ifs) <= min(1, i)
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        identifier(row)
        identifier(table)
        assert row != table and {row, table}.isdisjoint(rows | tables)
        for predicate in clause.ifs:
            assert isinstance(predicate, ast.Compare) and len(predicate.ops) == 1
            assert isinstance(predicate.ops[0], (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE))
            other, = predicate.comparators
            names = {field(predicate.left), field(other)}
            assert row in names and len(names & rows) == 1
        rows.add(row)
        tables.add(table)
    assert tables == set(data)
    nodes, depth, terms = arithmetic(comp.elt, rows)
    assert nodes <= 64 and depth <= 16 and terms <= 64
    return terms


def main():
    # Inspect the literal text, table bindings and handwritten body of each yield.
    tree = ast.parse(Path(__file__).with_name("stress.py").read_text(encoding="utf-8"))
    function, = (f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "cases")
    yields = [s.value.value for s in function.body
              if isinstance(s, ast.Expr) and isinstance(s.value, ast.Yield)]
    batch = tuple(cases())
    assert len(yields) == len(batch) == 8 and batch == tuple(cases())
    labels, texts = set(), set()
    for result, declaration in zip(batch, yields):
        assert type(result) is tuple and len(result) == 4
        label, source, data, expected = result
        assert type(label) is str and label.isascii() and label.islower()
        assert label.isidentifier() and not iskeyword(label) and len(label) <= 12
        assert label not in labels and source not in texts
        labels.add(label)
        texts.add(source)
        assert isinstance(declaration, ast.Tuple)
        title, literal, bindings, direct = declaration.elts
        assert isinstance(title, ast.Constant) and label == title.value
        assert isinstance(literal, ast.Constant) and source == literal.value
        assert isinstance(bindings, ast.Dict) and type(data) is dict
        assert len(bindings.keys) == len(data)
        for key, value in zip(bindings.keys, bindings.values):
            assert isinstance(key, ast.Constant) and isinstance(value, ast.Name)
            assert key.value == value.id and key.value in data
        for table in data.values():
            assert type(table) is tuple
            for row in table:
                assert type(row) is tuple and len(row) == 4 and all(map(integer, row))
        assert prod(max(1, len(t)) for t in data.values()) <= 2048
        terms = validate_source(source, data, direct)
        assert type(expected) is int
        assert (terms, expected) == ANSWERS[label], (label, terms, expected)
    assert labels == set(ANSWERS)
    print("Eight static expressions passed grammar, determinism, bounds and hand checks.")


if __name__ == "__main__":
    main()
