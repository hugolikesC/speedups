"""Validate the literal query and independently assemble individual plates."""

import ast
import builtins
from collections import Counter, defaultdict
import keyword
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def bounds(node, variables):
    if isinstance(node, ast.Subscript):
        assert node.value.id in variables and isinstance(node.slice, ast.Constant)
        assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mult))
    na, da, ta = bounds(node.left, variables)
    nb, db, tb = bounds(node.right, variables)
    return 1 + na + nb, 1 + max(da, db), ta * tb if isinstance(node.op, ast.Mult) else ta + tb


def syntax():
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    literal, = [s.value for s in module.body if isinstance(s, ast.Assign)
                and s.targets[0].id == "SOURCE"]
    assert isinstance(literal, ast.Constant) and literal.value == SOURCE
    assert len(SOURCE) <= 800 and SOURCE.isascii() and SOURCE.splitlines() == [SOURCE]
    fn, = [s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct"]
    assert len(fn.body) == 4 and isinstance(fn.body[-1], ast.Return)
    for stmt, name in zip(fn.body, ("orders", "dishes", "portions")):
        assert stmt.targets[0].id == name
        assert stmt.value.value.id == "data" and stmt.value.slice.value == name
    expr, = ast.parse(SOURCE).body
    assert isinstance(expr, ast.Expr)
    assert ast.dump(expr.value) == ast.dump(fn.body[-1].value)
    assert expr.value.func.id == "sum" and not expr.value.keywords
    gen, = expr.value.args
    assert isinstance(gen, ast.GeneratorExp)
    assert [g.iter.id for g in gen.generators] == ["orders", "dishes", "portions"]
    names, variables = set(), set()
    for clause in gen.generators:
        row = clause.target.id
        for name in (row, clause.iter.id):
            assert name[0].isalpha() and name.isidentifier() and name.isascii()
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            assert name not in names
            names.add(name)
        if variables:
            test, = clause.ifs
            assert isinstance(test, ast.Compare) and len(test.ops) == 1
            assert isinstance(test.ops[0], ast.Eq)
            assert test.left.value.id == row and test.comparators[0].value.id in variables
            for field in (test.left, test.comparators[0]):
                bounds(field, variables | {row})
        else:
            assert not clause.ifs
        variables.add(row)
    nodes, depth, terms = bounds(gen.elt, variables)
    assert nodes <= 64 and depth <= 16 and terms <= 12


def schema(seed, n):
    data = generate(seed, n)
    assert data == generate(seed, n)
    assert type(data) is dict and set(data) == {"orders", "dishes", "portions"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    orders = Counter(menu for menu, *_ in data["orders"])
    dishes = Counter(menu for menu, *_ in data["dishes"])
    assert orders.keys() == dishes.keys()
    if n >= 16:
        assert any(orders[m] > 1 and dishes[m] > 1 for m in orders)
    assert len({(m, r) for m, r, _, _ in data["dishes"]}) == n
    recipes = {r for r, *_ in data["portions"]}
    assert all(r in recipes and pieces in (1, 2) for _, r, pieces, _ in data["dishes"])
    assert all(0 < small < large for _, large, small, _ in data["portions"])
    assert all(reg > 0 and small >= 0 and staff >= 0 for _, reg, small, staff in data["orders"])
    return data


def weigh_plates(data):
    parts = defaultdict(list)
    for recipe, regular, small, _ in data["portions"]:
        parts[recipe].append((regular, small))
    menus = defaultdict(list)
    for menu, recipe, pieces, _ in data["dishes"]:
        for _ in range(pieces):
            menus[menu].extend(parts[recipe])
    grams = 0
    for menu, guests, children, staff in data["orders"]:
        regular = sum(a for a, _ in menus[menu])
        small = sum(b for _, b in menus[menu])
        for _ in range(guests):
            grams += regular
        for _ in range(children):
            grams += small
        for _ in range(staff):
            grams += regular
    return grams


def main():
    syntax()
    hand = {
        "orders": ((4, 2, 1, 1), (4, 1, 0, 0), (7, 3, 2, 0)),
        "dishes": ((4, 9, 2, 0), (4, 8, 1, 1), (7, 9, 1, 0)),
        "portions": ((9, 60, 40, 0), (9, 12, 8, 1), (8, 90, 60, 0)),
    }
    assert direct(hand) == weigh_plates(hand) == 1404
    for seed in (-9, 0, 1, 2, 13, 887, 2**53, -7841):
        for n in (1, 2, 3, 4, 5, 7, 9, 12, 15, 16, 17, 24):
            data = schema(seed, n)
            result = direct(data)
            assert type(result) is int and result == weigh_plates(data) > 0
    assert generate(1, 16) != generate(2, 16)
    schema(52, 8192)


if __name__ == "__main__":
    main()
