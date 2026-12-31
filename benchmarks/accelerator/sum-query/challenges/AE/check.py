"""Inspect the source trees and compare direct comprehensions with hand totals."""

import ast
import builtins
import keyword
import sys
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def identifier(name):
    assert name.isascii() and name.isidentifier() and not name.startswith("_")
    assert not keyword.iskeyword(name) and name not in vars(builtins)


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value <= 3
    return node.value.id


def arithmetic(node, rows):
    if isinstance(node, ast.Subscript):
        assert field(node) in rows
        return 1, 1, 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        arithmetic(node.operand, rows)
        return 2, 2, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, b, c = arithmetic(node.left, rows)
    x, y, z = arithmetic(node.right, rows)
    return a + x + 1, max(b, y) + 1, c * z if isinstance(node.op, ast.Mult) else c + z


def syntax(source, data, direct):
    assert type(source) is str and len(source) <= 800 and source.splitlines() == [source]
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert ast.dump(call) == ast.dump(direct)
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and len(call.args) == 1 and not call.keywords
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 8
    rows, names, used = set(), set(), set()
    for clause in gen.generators:
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        assert not clause.is_async and len(clause.ifs) <= int(bool(rows))
        alias = clause.target.id
        table = clause.iter.id
        identifier(alias)
        identifier(table)
        assert alias != table and {alias, table}.isdisjoint(rows | names)
        if clause.ifs:
            pred = clause.ifs[0]
            assert isinstance(pred, ast.Compare) and len(pred.ops) == 1
            assert isinstance(pred.ops[0], (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE))
            pair = {field(pred.left), field(pred.comparators[0])}
            assert alias in pair and len(pair & rows) == 1
            used.update(pair)
        rows.add(alias)
        names.add(table)
    assert names == set(data)
    nodes, depth, terms = arithmetic(gen.elt, rows)
    assert nodes <= 64 and depth <= 16 and terms <= 64
    used.update(n.id for n in ast.walk(gen.elt) if isinstance(n, ast.Name))
    assert rows - used
    return terms


def definitions():
    tree = ast.parse(Path(__file__).with_name("stress.py").read_text(encoding="utf-8"))
    outputs = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Yield):
            label, source, data, direct = node.value.elts
            assert isinstance(label, ast.Constant) and label.value not in outputs
            assert isinstance(source, ast.Constant) and isinstance(data, ast.Dict)
            assert all(isinstance(k, ast.Constant) and isinstance(v, ast.Name) and k.value == v.id
                       for k, v in zip(data.keys, data.values))
            outputs[label.value] = (source.value, direct)
    return outputs


def check():
    hand = {
        "flatfee": -7 * 2 * 3 * 5,
        "observers": (6 - 7 + 6) * 4,
        "inbetween": (4 * 5 - 3 * 2) * 3,
        "suffix": (14 - 2) * 2 * 4,
        "voidrun": 0,
        "staffed": (15 - 2) * (3 + 2) * 2,
        "rebate": (24 - 14) * 5 * 3,
        "wide": 1024 * (1 + 999_999 ** 6),
    }
    declarations = definitions()
    batch = tuple(cases())
    assert batch == tuple(cases()) and len(batch) == 8
    seen, sources = set(), set()
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, source, data, expected = case
        assert type(label) is str and label.isascii() and label.isidentifier()
        assert label.islower() and len(label) <= 20 and label not in seen
        assert source not in sources and source == declarations[label][0]
        seen.add(label)
        sources.add(source)
        assert type(data) is dict and all(type(k) is str for k in data)
        for table in data.values():
            assert type(table) is tuple
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        choices = prod(max(1, len(table)) for table in data.values())
        assert choices <= 2048
        terms = syntax(source, data, declarations[label][1])
        if label == "wide":
            assert terms == 64 and choices == 2048
        assert type(expected) is int and expected == hand[label], (label, expected)
    assert seen == set(hand) == set(declarations)


if __name__ == "__main__":
    check()
    print("All eight source trees, bounds and hand answers passed.")
