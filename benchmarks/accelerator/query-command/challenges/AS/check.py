"""Check the fixed query shape and enumerate its small input tables."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value <= 3
    return node.value.id, node.slice.value


def arithmetic(node):
    if isinstance(node, ast.Subscript):
        return field(node)
    assert isinstance(node, ast.BinOp) and type(node.op) in (ast.Mult, ast.Sub)
    return type(node.op), arithmetic(node.left), arithmetic(node.right)


def predicate(loop):
    test, = loop.ifs
    assert isinstance(test, ast.Compare)
    op, = test.ops
    other, = test.comparators
    return field(test.left), type(op), field(other)


def check_source(source):
    assert type(source) is str and 0 < len(source) <= 800
    assert all(" " <= ch <= "~" for ch in source)
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert isinstance(call, ast.Call) and not call.keywords
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    names = set()
    for loop in gen.generators:
        assert not loop.is_async
        for node in (loop.target, loop.iter):
            assert isinstance(node, ast.Name)
            name = node.id
            assert name[0].isalpha() and not keyword.iskeyword(name)
            assert name not in vars(builtins) and name not in names
            names.add(name)
    assert [(loop.target.id, loop.iter.id) for loop in gen.generators] == [
        ("plan", "scenarios"), ("sale", "sales"), ("tier", "tiers")
    ]
    first, middle, last = gen.generators
    assert not first.ifs
    assert predicate(middle) == (("sale", 0), ast.NotEq, ("plan", 0))
    assert predicate(last) == (("tier", 0), ast.Lt, ("sale", 1))
    weight = (ast.Mult, ("plan", 1), ("sale", 1))
    margin = (ast.Sub, ("sale", 2), ("sale", 3))
    assert arithmetic(gen.elt) == (ast.Mult, (ast.Mult, weight, margin), ("tier", 1))
    for node in ast.walk(gen):
        if isinstance(node, ast.Constant):
            assert ast.get_source_segment(source, node) == str(node.value)


def oracle(data):
    # Visit sales first and charge revenue and expense separately.
    # Accumulate excluded rows independently for the boundary checks.
    combinations = len(data["sales"]) * len(data["tiers"]) * len(data["scenarios"])
    assert combinations < 100000
    retained = omitted = visits = 0
    for channel, units, price, cost in data["sales"]:
        for minimum, rate, _, _ in data["tiers"]:
            for offline, weight, _, _ in data["scenarios"]:
                visits += 1
                if units <= minimum:
                    continue
                revenue = price * units * rate * weight
                expense = cost * units * rate * weight
                if channel == offline:
                    omitted += revenue - expense
                else:
                    retained += revenue - expense
    assert visits == combinations
    return retained, omitted


def fits(x):
    return -(1 << 63) <= x < (1 << 63)


def main():
    records = cases()
    assert len(records) == 8 and records == cases()
    common = records[0][1]
    check_source(common)
    labels, tables, answers = set(), set(), set()
    hidden_overflow = False
    subtraction_overflow = set()
    for item in records:
        assert type(item) is tuple and len(item) == 4
        label, source, data, expected = item
        assert type(label) is str and 0 < len(label) <= 40
        assert label.isascii() and label.isprintable() and label not in labels
        labels.add(label)
        assert type(source) is str and source == common
        assert type(data) is dict and set(data) == {"scenarios", "sales", "tiers"}
        for table in data.values():
            assert type(table) is tuple and len(table) <= 256
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
        identity = (data["scenarios"], data["sales"], data["tiers"])
        assert identity not in tables
        tables.add(identity)
        got, omitted = oracle(data)
        assert type(expected) is int and got == expected, (label, got, expected)
        answers.add(got)
        if len(data["scenarios"]) == 1:
            full = got + omitted
            if fits(got) and not fits(full) and not fits(omitted):
                hidden_overflow = True
            if not fits(got) and fits(full) and fits(omitted):
                subtraction_overflow.add(got)
    limit = 1 << 63
    assert hidden_overflow
    assert {-limit - 1, limit} <= subtraction_overflow
    assert {-limit, 0, limit - 1} <= answers


if __name__ == "__main__":
    main()
