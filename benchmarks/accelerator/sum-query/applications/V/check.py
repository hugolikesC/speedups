"""Inspect the submitted query without executing source text."""

import ast
import builtins
from inspect import getsource
from itertools import product
from keyword import iskeyword
from math import prod
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


NAMES = ("itineraries", "campsites", "rentals", "packages")


def arithmetic(node, used):
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name) and isinstance(node.slice, ast.Constant)
        assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
        used.add(node.value.id)
        return 1, 1, 1
    assert isinstance(node, ast.BinOp)
    assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    n1, d1, t1 = arithmetic(node.left, used)
    n2, d2, t2 = arithmetic(node.right, used)
    terms = t1 * t2 if isinstance(node.op, ast.Mult) else t1 + t2
    return n1 + n2 + 1, 1 + max(d1, d2), terms


def check_query():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    function, = ast.parse(getsource(direct)).body
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(call) == ast.dump(function.body[-1].value)
    assert isinstance(call, ast.Call) and not call.keywords
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    comp, = call.args
    assert isinstance(comp, ast.GeneratorExp) and len(comp.generators) == 4
    names = set(NAMES)
    for clause, table in zip(comp.generators, NAMES):
        assert not clause.is_async and not clause.ifs
        assert isinstance(clause.iter, ast.Name) and clause.iter.id == table
        assert isinstance(clause.target, ast.Name) and clause.target.id not in names
        names.add(clause.target.id)
    for name in names:
        assert name.isascii() and name.isidentifier() and not name.startswith("_")
        assert not iskeyword(name) and not hasattr(builtins, name)
    used = set()
    nodes, depth, terms = arithmetic(comp.elt, used)
    assert nodes <= 64 and depth <= 16 and terms <= 12 and used == names.difference(NAMES)


def checked_data(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and tuple(data) == NAMES
    assert data == generate(seed, n)
    assert max(map(len, data.values())) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        if n >= 16:
            assert len(table) > 1
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1000000 for x in row)
    assert all(1 <= people <= 4 and 1 <= cars <= 2
               for _, people, cars, _ in data["itineraries"])
    return data


def separate_bills(data):
    tables = tuple(data[name] for name in NAMES)
    assert prod(map(len, tables)) <= 4096
    margin = 0
    for plan, site, rental, extras in product(*tables):
        nights, guests, vehicles, allowance = plan
        land, admission, parking, booking = site
        daily, minutes, labor, cleaning = rental
        bedding, laundry, stove, delivery = extras
        campsite_bill = booking + nights * land
        campsite_bill += nights * guests * admission + vehicles * nights * parking
        shelter_bill = nights * daily + labor * minutes + cleaning
        kit_bill = delivery + stove * nights + guests * (laundry + nights * bedding)
        margin += allowance - campsite_bill - shelter_bill - kit_bill
    return margin


def main():
    check_query()
    for seed in range(12):
        for n in (1, 2, 5, 8):
            data = checked_data(seed, n)
            result = direct(data)
            assert type(result) is int and result == separate_bills(data)
    hand = {
        "itineraries": ((3, 4, 2, 35000),),
        "campsites": ((2000, 300, 100, 500),),
        "rentals": ((2500, 20, 50, 700),),
        "packages": ((400, 300, 500, 800),),
    }
    assert direct(hand) == 35000 - 10700 - 9200 - 8300 == 6800
    hand["itineraries"] += ((3, 4, 2, 21400),)
    assert direct(hand) == 0
    checked_data(117, 16)
    checked_data(919, 8192)
    print("Syntax, schema, 48 tiny queries and hand totals passed")


if __name__ == "__main__":
    main()
