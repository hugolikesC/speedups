"""Verify the expression, generator and per-quarter meal accounting."""

import ast
import inspect
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def count_terms(expr):
    if not isinstance(expr, ast.BinOp):
        return 1
    left = count_terms(expr.left)
    right = count_terms(expr.right)
    if isinstance(expr.op, ast.Mult):
        return left * right
    assert isinstance(expr.op, (ast.Add, ast.Sub))
    return left + right


def check_expression():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    expression = ast.parse(SOURCE, mode="eval").body
    function = ast.parse(inspect.getsource(direct)).body[0]
    result = function.body[-1]
    assert isinstance(result, ast.Return)
    assert ast.dump(expression) == ast.dump(result.value)
    assert isinstance(expression.func, ast.Name) and expression.func.id == "sum"
    generator, = expression.args
    assert isinstance(generator, ast.GeneratorExp)
    assert len(generator.generators) == 4
    assert count_terms(generator.elt) <= 12


def check_schema(data, n):
    assert type(data) is dict
    assert set(data) == {"stops", "trucks", "drills", "forecasts"}
    assert len(data["stops"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1_000_000 <= x <= 1_000_000 for x in row)


def simulate(data):
    """Track inventory and unfilled orders one quarter hour at a time."""
    total = 0
    for stop, truck, drill, crowd in product(
        data["stops"], data["trucks"], data["drills"], data["forecasts"]
    ):
        zone, minimum, quarters, preorders = stop
        rate, layout, hot, cold = truck
        kitchen, packing, payment, delay = drill
        district, singles, pairs, group = crowd
        if rate < minimum or district != zone or layout != kitchen:
            continue
        inventory = hot + cold
        orders = preorders + group
        for tick in range(quarters):
            orders += singles + pairs + pairs
            if tick >= delay:
                inventory += rate
                inventory -= packing
                inventory -= payment
        total += inventory - orders
    return total


def compare(data):
    observed = direct(data)
    assert type(observed) is int
    expected = simulate(data)
    assert observed == expected, (observed, expected)


def check_boundaries():
    # Only the truck exactly at the posted minimum can serve this stop.
    data = {
        "stops": ((1, 20, 4, 10),),
        "trucks": ((19, 2, 4, 2), (20, 2, 4, 2)),
        "drills": ((2, 1, 2, 1), (1, 0, 0, 0)),
        "forecasts": ((1, 8, 2, 8), (0, 3, 1, 0)),
    }
    # Six prepared meals plus 51 cooked, against 66 orders.
    compare(data)
    assert direct(data) == -9
    data["drills"] *= 2
    data["forecasts"] *= 3
    compare(data)
    assert direct(data) == -54
    data["trucks"] = data["trucks"][:1]
    compare(data)
    assert direct(data) == 0


def main():
    check_expression()
    check_boundaries()
    for seed in (0, 1, 13, 29, 107, 631, -5, 2**34 + 11):
        for n in range(1, 8):
            data = generate(seed, n)
            check_schema(data, n)
            assert data == generate(seed, n)
            compare(data)

    data = generate(71, 16)
    check_schema(data, 16)
    assert data != generate(72, 16)
    # Confirm a many-to-many match across every edge without a full join.
    assert sum(row[0] == 0 and row[1] <= 16 for row in data["stops"]) >= 2
    assert sum(row[1] == 0 and row[0] >= 16 for row in data["trucks"]) >= 2
    for name in ("drills", "forecasts"):
        assert sum(row[0] == 0 for row in data[name]) >= 2

    check_schema(generate(88, 8192), 8192)
    print("Passed expression, schema, deterministic generation and 59 small queries.")


if __name__ == "__main__":
    main()
