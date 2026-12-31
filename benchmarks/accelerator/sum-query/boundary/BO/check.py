"""Check catalogue generation, source equivalence and individual box bills."""

import ast
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


TABLES = ("plans", "mains", "sides", "dressings")


def check_source():
    text = workload.SOURCE
    assert type(text) is str and text.isascii() and len(text) <= 800
    assert text.splitlines() == [text]
    statement, = ast.parse(text).body
    assert isinstance(statement, ast.Expr)
    tree = ast.parse(Path(workload.__file__).read_text(encoding="utf-8"))
    direct, = (f for f in tree.body if isinstance(f, ast.FunctionDef)
               and f.name == "direct")
    returned, = (s.value for s in direct.body if isinstance(s, ast.Return))
    assert ast.dump(statement.value) == ast.dump(returned)
    assert returned.func.id == "sum"
    expression, = returned.args
    assert tuple(g.iter.id for g in expression.generators) == TABLES
    assert sum(1 for _ in ast.walk(expression.elt)) <= 64
    assert any(isinstance(op, ast.NotEq) for op in ast.walk(expression))


def schema(data, n):
    assert type(data) is dict and set(data) == set(TABLES)
    indices = range(n) if n <= 16 else (0, 1, 2, n // 2, n - 1)
    for name in TABLES:
        rows = data[name]
        assert type(rows) is tuple and len(rows) == n
        for i in indices:
            row = rows[i]
            assert type(row) is tuple and len(row) == 4 and row[0] == i + 1
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)


def individual_bills(data):
    # Visit complete baskets in reverse table order and bill each portion.
    total = accepted = 0
    for sauce, extra, dish, kit in product(data["dressings"], data["sides"],
                                          data["mains"], data["plans"]):
        _, style, grams, rate = sauce
        _, side_base, needed, side_price = extra
        _, site, dish_base, dish_price = dish
        _, kitchen, portions, packing = kit
        if style != needed or dish_base == side_base or site != kitchen:
            continue
        accepted += 1
        total += packing
        for _ in range(portions):
            total += dish_price
            total += side_price
            total += grams * rate
    return total, accepted


def check():
    check_source()
    cases = 0
    for seed in (0, 1, -7, 39, 204, 9037, 10**30 + 5):
        for n in range(1, 9):
            data = workload.generate(seed, n)
            schema(data, n)
            assert data == workload.generate(seed, n)
            expected, accepted = individual_bills(data)
            assert accepted >= 1 and (n != 2 or accepted == 8)
            actual = workload.direct(data)
            assert type(actual) is int and actual == expected, (seed, n)
            cases += 1
        medium = workload.generate(seed, 16)
        schema(medium, 16)
        for name, column in zip(TABLES, (1, 1, 2, 1)):
            assert sum(row[column] == 0 for row in medium[name]) >= 2

    basket = {"plans": ((1, 5, 3, 175),), "mains": ((1, 5, 2, 610),),
              "sides": ((1, 3, 4, 140),), "dressings": ((1, 4, 20, 2),)}
    assert workload.direct(basket) == 2545
    for name, row in (("plans", (1, 6, 3, 175)), ("sides", (1, 2, 4, 140)),
                      ("dressings", (1, 3, 20, 2))):
        assert workload.direct({**basket, name: (row,)}) == 0
    twice = {name: (row, (2,) + row[1:]) for name, (row,) in basket.items()}
    assert workload.direct(twice) == 16 * 2545

    schema(workload.generate(-11, 8192), 8192)
    print(cases, "tiny catalogues, five billing cases and generation checks passed")


if __name__ == "__main__":
    check()
