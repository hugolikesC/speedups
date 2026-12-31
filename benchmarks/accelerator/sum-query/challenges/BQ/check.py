"""Check the literal queries against their handwritten counterparts and sums."""

import ast
import builtins
import keyword
import sys
from math import prod
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stress import cases


HAND = {
    # Products of endpoint totals within each matching key.
    "front": 14 * 6 + 2 * 2 - 1 * 4 + 2 * 2,
    "back": 4 * 2 + (-1) * (-1) + 7 * 2,
    # The duplicated ask contributes -64 each time.
    "rising": -64 * 2 + 42 + 28,
    "falling": -64 * 2 + 42 + 28,
    # Contributions of the three pivot rows in their original order.
    "paired": 58 - 250 + 16,
    "crossed": -171 - 18 + 78,
    # The two opposite cubes cancel, leaving four offsets and two small terms.
    "residual": 4 * 4 + 3 - 2,
    # The first route reaches the duplicated end, the other has one completion.
    "relay": 2 * (2 * 13 + 10 + 11) + (-5 * 7 + 20 - 40),
}


def integer(value):
    return type(value) is int and abs(value) <= 1_000_000


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant)
    assert type(node.slice.value) is int and node.slice.value in (0, 3)
    return node.value.id


def arithmetic(node, names):
    if isinstance(node, ast.Subscript):
        assert field(node) in names
        return 1, 1, 1
    if isinstance(node, ast.Constant):
        assert integer(node.value)
        return 1, 1, 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        assert isinstance(node.operand, ast.Constant) and integer(node.operand.value)
        return 2, 2, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    n, d, x = arithmetic(node.left, names)
    m, e, y = arithmetic(node.right, names)
    terms = x * y if isinstance(node.op, ast.Mult) else x + y
    return n + m + 1, max(d, e) + 1, terms


def grammar(source, data, direct):
    assert type(source) is str and source.splitlines() == [source] and len(source) <= 800
    expression, = ast.parse(source).body
    assert isinstance(expression, ast.Expr)
    call = expression.value
    assert ast.dump(call) == ast.dump(direct)
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 8
    rows, tables = set(), set()
    for clause in gen.generators:
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            assert name not in rows and name not in tables
        assert row != table and not clause.is_async
        assert len(clause.ifs) <= int(bool(rows))
        if clause.ifs:
            condition, = clause.ifs
            assert isinstance(condition, ast.Compare)
            op, = condition.ops
            assert isinstance(op, (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE))
            right, = condition.comparators
            names = {field(condition.left), field(right)}
            assert row in names and len(rows & names) == 1
        rows.add(row)
        tables.add(table)
    assert tables == set(data)
    nodes, depth, terms = arithmetic(gen.elt, rows)
    assert nodes <= 64 and depth <= 16 and terms <= 64


def verify(case, written):
    assert type(case) is tuple and len(case) == 4
    label, source, data, expected = case
    assert type(label) is str and label.isascii() and label.islower()
    assert label.isidentifier() and len(label) <= 16 and not keyword.iskeyword(label)
    assert type(data) is dict and all(type(key) is str for key in data)
    assert prod(max(1, len(table)) for table in data.values()) <= 2048
    for table in data.values():
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4 and all(map(integer, row))
    assert type(expected) is int and expected == HAND[label], (label, expected, HAND[label])
    assert isinstance(written, ast.Tuple)
    tag, text, bindings, direct = written.elts
    assert isinstance(tag, ast.Constant) and tag.value == label
    assert isinstance(text, ast.Constant) and text.value == source
    assert isinstance(bindings, ast.Dict) and len(bindings.keys) == len(data)
    for key, value in zip(bindings.keys, bindings.values):
        assert isinstance(key, ast.Constant) and key.value in data
        assert isinstance(value, ast.Name) and key.value == value.id
    grammar(source, data, direct)


def relationships(inputs):
    assert inputs["front"] == inputs["back"]
    for name in ("asks", "bids"):
        a, b = (inputs[label][name] for label in ("rising", "falling"))
        assert a != b and sorted(a) == sorted(b)
    p, q = (inputs[label]["pivots"] for label in ("paired", "crossed"))
    assert sorted(p) != sorted(q)
    assert all(sorted(x) == sorted(y) for x, y in zip(zip(*p), zip(*q)))
    assert inputs["paired"]["west"] == inputs["crossed"]["west"]
    assert inputs["paired"]["east"] == inputs["crossed"]["east"]


if __name__ == "__main__":
    samples = tuple(cases())
    assert samples == tuple(cases()) and len(samples) == 8
    assert {case[0] for case in samples} == set(HAND)
    assert len({case[1] for case in samples}) == 8
    module = ast.parse((HERE / "stress.py").read_text(encoding="utf-8"))
    yields = sorted((s for s in ast.walk(module) if isinstance(s, ast.Yield)),
                    key=lambda item: item.lineno)
    for sample, statement in zip(samples, yields, strict=True):
        verify(sample, statement.value)
    relationships({label: data for label, _, data, _ in samples})
    print("Eight sources, handwritten expressions, hand totals and row relationships verified.")
