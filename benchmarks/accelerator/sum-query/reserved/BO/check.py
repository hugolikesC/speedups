"""Static syntax, generated data and independent quote accounting checks."""

import ast
from collections import Counter
from inspect import getsource
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def check_syntax():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    parsed = ast.parse(SOURCE).body
    assert len(parsed) == 1 and isinstance(parsed[0], ast.Expr)
    expression = parsed[0].value
    definition = ast.parse(getsource(direct)).body[0]
    statement = definition.body[-1]
    assert isinstance(statement, ast.Return)
    assert ast.dump(expression) == ast.dump(statement.value)
    assert isinstance(expression, ast.Call) and expression.func.id == "sum"
    clauses = expression.args[0].generators
    assert tuple(c.iter.id for c in clauses) == ("orders", "flowers", "boxes")
    assert tuple(len(c.ifs) for c in clauses) == (0, 1, 1)
    assert isinstance(clauses[1].ifs[0].ops[0], ast.Eq)
    assert isinstance(clauses[2].ifs[0].ops[0], ast.LtE)


def check_schema(data, n):
    assert type(data) is dict and set(data) == {"orders", "flowers", "boxes"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        sample = table if n <= 16 else (table[0], table[n // 2], table[-1])
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)


def ledger(data):
    # Total the invoice and cost columns separately, using order-wide units.
    assert max(map(len, data.values())) <= 16
    revenue = purchases = labour = setup = 0
    for carton, offer, ticket in product(data["boxes"], data["flowers"], data["orders"]):
        shade, shell, liner, printing = carton
        family, lightest_allowed, stem_price, arranging = offer
        wanted, units, stems, retail = ticket
        if family != wanted or shade > lightest_allowed:
            continue
        revenue += units * retail
        purchases += (stems * units) * stem_price + units * shell + units * liner
        labour += units * arranging
        setup += printing
    return revenue - purchases - labour - setup


def verify(data, known=None):
    expected = ledger(data)
    if known is not None:
        assert known == expected
    result = direct(data)
    assert type(result) is int and result == expected


def hand_checks():
    # A three-box batch leaves 400 cents per box before one 250-cent charge.
    order = (5, 3, 10, 2000)
    offer = (5, 35, 80, 300)
    tie = (35, 400, 100, 250)
    pale = (36, 400, 100, 250)
    verify({"orders": (order,), "flowers": (offer,), "boxes": (tie,)}, 950)
    verify({"orders": (order,), "flowers": (offer,), "boxes": (pale,)}, 0)
    verify({"orders": ((5, 3, 10, 1000),), "flowers": (offer,), "boxes": (tie,)}, -2050)
    verify({"orders": (order, (6, 3, 10, 2000)), "flowers": (offer, offer),
            "boxes": (pale, tie)}, 1900)


def main():
    check_syntax()
    hand_checks()
    for seed in (0, 1, -1, 17, 62, -321, 2**65 + 11, -2**78 - 93):
        for n in (1, 2, 3, 4, 5, 7, 11, 16):
            data = generate(seed, n)
            assert data == generate(seed, n)
            check_schema(data, n)
            verify(data)
            if n == 16:
                buyers = Counter(row[0] for row in data["orders"])
                offers = Counter(row[0] for row in data["flowers"])
                assert any(count >= 2 and offers[key] >= 2 for key, count in buyers.items())
                assert sum(row[0] <= 25 for row in data["boxes"]) >= 2
    check_schema(generate(-495, 8192), 8192)


if __name__ == "__main__":
    main()
