"""Check the written query against an independent invoice calculation."""

import ast
from itertools import product
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def check_source():
    assert SOURCE.isascii() and len(SOURCE) <= 800 and "\n" not in SOURCE
    formula, = ast.parse(SOURCE).body
    assert isinstance(formula, ast.Expr)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    body, = (node.body for node in module.body
             if isinstance(node, ast.FunctionDef) and node.name == "direct")
    assert isinstance(body[-1], ast.Return)
    assert ast.dump(formula.value) == ast.dump(body[-1].value)


def check_schema(data, n):
    assert type(data) is dict and set(data) == {"cups", "cartons", "orders", "saucers"}
    for key, table in data.items():
        assert type(key) is str and type(table) is tuple and len(table) == n
        for line, row in enumerate(table, 1):
            assert type(row) is tuple and len(row) == 4 and row[3] == line
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)


def invoices(data):
    revenue = purchases = printing = 0
    choices = product(data["cartons"], data["saucers"], data["cups"], data["orders"])
    for carton, saucer, cup, order in choices:
        width, packing, setup, _ = carton
        recess, diameter, plate_cost, _ = saucer
        foot, finish, cup_cost, _ = cup
        wanted, quantity, price, _ = order
        if diameter > width or foot != recess or wanted != finish:
            continue
        revenue += price * quantity
        purchases += cup_cost * quantity + plate_cost * quantity + packing * quantity
        printing += setup
    return revenue - purchases - printing


def boundary_checks():
    # Only the exact fit qualifies. One carton is a millimetre too small.
    data = {
        "orders": ((0, 12, 800, 1), (4, 24, 950, 2)),
        "cups": ((1, 0, 400, 1), (3, 1, 360, 2)),
        "saucers": ((1, 144, 150, 1), (3, 140, 90, 2)),
        "cartons": ((143, 60, 500, 1), (144, 60, 500, 2)),
    }
    assert direct(data) == invoices(data) == 1780
    data["cartons"] = ((140, 60, 500, 1), (143, 60, 500, 2))
    assert direct(data) == invoices(data) == 0
    # Sixteen loss-making offers, each with its own setup fee.
    data = {
        "orders": ((0, 12, 660, 1), (0, 12, 660, 2)),
        "cups": ((1, 0, 650, 1), (1, 0, 650, 2)),
        "saucers": ((1, 144, 240, 1), (1, 144, 240, 2)),
        "cartons": ((152, 135, 1900, 1), (152, 135, 1900, 2)),
    }
    assert direct(data) == invoices(data) == -100480


def main():
    check_source()
    boundary_checks()
    for seed in range(-3, 7):
        for n in range(1, 9):
            data = generate(seed, n)
            check_schema(data, n)
            assert data == generate(seed, n)
            answer = direct(data)
            assert type(answer) is int and answer == invoices(data), (seed, n)

    data = generate(71, 16)
    check_schema(data, 16)
    for table, pair in (("orders", (0,)), ("cups", (1, 0)),
                        ("saucers", (1, 144)), ("cartons", (144,))):
        assert sum(row[:len(pair)] == pair for row in data[table]) >= 2
    check_schema(generate(97, 8192), 8192)
    print("Passed syntax, schema, determinism, 80 small queries and three hand cases")


if __name__ == "__main__":
    main()
