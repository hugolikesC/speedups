"""Check the static query and independently price small booking samples."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def syntax():
    assert SOURCE.isascii() and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    query = ast.parse(SOURCE, mode="eval").body
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    definition, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    returned, = (part for part in ast.walk(definition) if isinstance(part, ast.Return))
    assert ast.dump(query) == ast.dump(returned.value)
    assert query.func.id == "sum"
    expression, = query.args
    assert isinstance(expression, ast.GeneratorExp)
    assert [loop.iter.id for loop in expression.generators] == ["bookings", "tariffs"]
    assert len(expression.generators[1].ifs) == 1


def schema(data, n):
    assert type(data) is dict and set(data) == {"bookings", "tariffs"}
    for name, table in data.items():
        assert type(table) is tuple and len(table) == n
        sample = table if n < 8192 else (table[0], table[n // 2], table[-1])
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)
            if name == "bookings":
                assert 2 <= row[0] <= 8 and all(row[1:])
            else:
                assert row[0] in (4, 6, 8) and row[1] > 0


def totals(data):
    # Account for available budgets, hire charges and handling separately.
    by_size = {}
    for capacity, daily, prep, pickup in data["tariffs"]:
        count, charges, fees = by_size.get(capacity, (0, 0, 0))
        by_size[capacity] = count + 1, charges + daily, fees + prep + pickup
    funds = rentals = handling = pairs = 0
    for needed, units, days, allowance in data["bookings"]:
        unit_days = units * days
        for capacity, (count, charges, fees) in by_size.items():
            if capacity < needed:
                continue
            pairs += count
            funds += unit_days * allowance * count
            rentals += unit_days * charges
            handling += units * fees
    return funds - rentals - handling, pairs


def verify():
    hand = {"bookings": ((4, 2, 3, 400), (7, 1, 1, 280)),
            "tariffs": ((4, 350, 30, 20), (8, 420, 80, 40))}
    assert direct(hand) == 200 - 360 - 260
    assert totals(hand) == (-420, 3)
    for seed in (-91, 0, 1, 812, 42_906_117):
        for n in range(1, 25):
            data = generate(seed, n)
            schema(data, n)
            assert data == generate(seed, n)
            expected, pairs = totals(data)
            actual = direct(data)
            assert type(actual) is int and actual == expected
            if n > 1:
                assert pairs >= (n // 2) * n
            if n >= 16:
                assert len({row[0] for row in data["tariffs"]}) < n
                assert len({row[0] for row in data["bookings"]}) < n
    schema(generate(681, 8192), 8192)


if __name__ == "__main__":
    syntax()
    verify()
