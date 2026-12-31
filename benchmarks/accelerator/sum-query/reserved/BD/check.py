"""Check the literal query and independently assign each pair of orders."""

import ast
import inspect
from itertools import permutations
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import SOURCE, direct, generate


def check_source():
    assert SOURCE.isascii() and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    expression = ast.parse(SOURCE, mode="eval").body
    function = ast.parse(inspect.getsource(direct)).body[0]
    statement = function.body[-1]
    assert isinstance(statement, ast.Return)
    assert ast.dump(expression) == ast.dump(statement.value)


def inputs(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and data == generate(seed, n)
    assert set(data) == {"drinks", "drink_rates", "snacks", "snack_rates"}
    for rows in data.values():
        assert type(rows) is tuple and len(rows) == n
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
    for name in ("drink_rates", "snack_rates"):
        assert len({row[:2] for row in data[name]}) == n
        assert all(1 <= row[1] <= 4 for row in data[name])
    return data


def per_order_pair(data):
    # Treat each ticket separately and try all ordered pairs of staff.
    brew = {(r, w): (small, large) for r, w, small, large in data["drink_rates"]}
    prep = {(r, w): (setup, each) for r, w, setup, each in data["snack_rates"]}
    total = 0
    for drink, regular, large, handoff in data["drinks"]:
        for food, portions, packs, wrap in data["snacks"]:
            for first, second in permutations(range(1, 5), 2):
                if (drink, first) not in brew or (food, second) not in prep:
                    continue
                small_time, large_time = brew[drink, first]
                setup, portion_time = prep[food, second]
                total += handoff + setup
                total += sum([small_time] * regular + [large_time] * large)
                total += sum([portion_time] * portions + [wrap] * packs)
    return total


def main():
    check_source()
    for seed in (-77, 0, 1, 29, 3801, 2**63 + 3):
        for n in (1, 2, 3, 4, 5, 8, 11, 12, 16, 17):
            data = inputs(seed, n)
            result = direct(data)
            assert type(result) is int and result == per_order_pair(data), (seed, n)
            assert n == 1 or result > 0

    # Only the second snack worker is eligible. Both identical drinks count.
    sample = {
        "drinks": ((5, 2, 1, 11), (5, 2, 1, 11)),
        "drink_rates": ((5, 1, 10, 17), (7, 4, 20, 21)),
        "snack_rates": ((2, 1, 1, 1), (2, 3, 5, 7)),
        "snacks": ((2, 3, 2, 4), (9, 1, 1, 1)),
    }
    assert direct(sample) == per_order_pair(sample) == 164
    inputs(5903, 8192)


if __name__ == "__main__":
    main()
