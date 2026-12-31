"""Check the static formula and independently bill every eligible combination."""

import ast
import builtins
import keyword
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def column(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant)
    index = node.slice.value
    assert type(index) is int and 0 <= index <= 3
    return node.value.id, index


def arithmetic(node):
    if isinstance(node, ast.Subscript):
        return column(node), 1, 1, 1
    assert isinstance(node, ast.BinOp)
    op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
    left, ln, lh, lt = arithmetic(node.left)
    right, rn, rh, rt = arithmetic(node.right)
    terms = lt * rt if op == "*" else lt + rt
    return (op, left, right), ln + rn + 1, max(lh, rh) + 1, terms


def verify_source(source):
    assert type(source) is str and 0 < len(source) <= 800
    assert source.isascii() and source.isprintable()
    tree = ast.parse(source)
    assert len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant):
            assert ast.get_source_segment(source, node) == str(node.value)
    call = tree.body[0].value
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords and len(call.args) == 1
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 3
    names = set()
    tables = []
    relations = (
        ("rate", "tariffs", None),
        ("bid", "offers", (("bid", 0), ast.NotEq, ("rate", 0))),
        ("pack", "loads", (("pack", 0), ast.Lt, ("bid", 3))),
    )
    for clause, (row, table, test) in zip(gen.generators, relations):
        assert not clause.is_async and isinstance(clause.target, ast.Name)
        assert isinstance(clause.iter, ast.Name)
        assert (clause.target.id, clause.iter.id) == (row, table)
        for name in (row, table):
            assert name[0].isalpha() and name.isidentifier() and name.isascii()
            assert name not in names and name not in vars(builtins)
            assert not keyword.iskeyword(name)
            names.add(name)
        tables.append(table)
        if test is None:
            assert not clause.ifs
            continue
        assert len(clause.ifs) == 1
        comparison = clause.ifs[0]
        assert isinstance(comparison, ast.Compare)
        assert len(comparison.ops) == len(comparison.comparators) == 1
        assert (
            column(comparison.left),
            type(comparison.ops[0]),
            column(comparison.comparators[0]),
        ) == test

    shape, nodes, depth, terms = arithmetic(gen.elt)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    required = ("+", ("rate", 1), ("rate", 2))
    for part in (1, 2):
        required = ("-", required, ("bid", part))
    required = ("*", required, ("rate", 3))
    for part in range(4):
        required = ("*", required, ("pack", part))
    assert shape == required
    return tuple(tables)


def bill(data):
    current = alternative = 0
    low = high = 0
    for cartons, units, shipments, months in data["loads"]:
        pieces = (cartons * units) * (shipments * months)
        for supplier, material, labor, limit in data["offers"]:
            if cartons >= limit:
                continue
            for incumbent, stock, work, accounts in data["tariffs"]:
                if supplier == incumbent:
                    continue
                volume = pieces * accounts
                old = volume * stock + volume * work
                new = volume * labor + volume * material
                current += old
                alternative += new
                low = min(low, old - new)
                high = max(high, old - new)
    return current - alternative, low, high


def check():
    suite = cases()
    assert len(suite) == 8 and suite == cases()
    labels, problems, totals = set(), set(), set()
    sources = set()
    cancellation = False
    opposite_prices = False
    for case in suite:
        assert type(case) is tuple and len(case) == 4
        label, source, data, expected = case
        assert type(label) is str and 0 < len(label) <= 32
        assert label.isascii() and label.isprintable() and label not in labels
        labels.add(label)
        sources.add(source)
        names = verify_source(source)
        assert type(data) is dict and set(data) == set(names)
        visits = 1
        for table in data.values():
            assert type(table) is tuple and len(table) <= 256
            visits *= len(table)
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)
        assert visits < 100000
        key = tuple(data[name] for name in names)
        assert key not in problems
        problems.add(key)
        answer, low, high = bill(data)
        assert type(expected) is int and answer == expected, (label, answer, expected)
        totals.add(answer)
        current = {r[0]: r[1] + r[2] for r in data["tariffs"]}
        offered = {r[0]: r[1] + r[2] for r in data["offers"]}
        if current.keys() == offered.keys() and len(set(current.values())) >= 3:
            if len({current[k] + offered[k] for k in current}) == 1:
                opposite_prices = True
        if answer == 1 and low < -(2**63) and high >= 2**63:
            cancellation = True
    assert len(sources) == 1 and cancellation and opposite_prices
    assert {0, -(2**63), 2**63 - 1, 2**63} <= totals
    assert min(totals) < -(2**63) and max(totals) > 2**63


if __name__ == "__main__":
    check()
