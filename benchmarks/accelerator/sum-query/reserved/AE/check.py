"""Check the source, records and small quote totals without executing text."""

import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def check_source():
    module = ast.parse(Path(__file__).with_name("workload.py").read_text(encoding="utf-8"))
    assignment = next(node for node in module.body if isinstance(node, ast.Assign)
                      and node.targets[0].id == "SOURCE")
    assert isinstance(assignment.value, ast.Constant) and assignment.value.value == SOURCE
    assert 0 < len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    function = next(node for node in module.body if isinstance(node, ast.FunctionDef)
                    and node.name == "direct")
    parsed = ast.parse(SOURCE).body
    assert len(parsed) == 1 and isinstance(parsed[0], ast.Expr)
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(parsed[0].value) == ast.dump(function.body[-1].value)
    clauses = parsed[0].value.args[0].generators
    assert tuple(c.iter.id for c in clauses) == ("bundles", "shelves", "departures")
    assert tuple(len(c.ifs) for c in clauses) == (0, 1, 1)
    assert isinstance(clauses[1].ifs[0].ops[0], ast.Lt)
    assert isinstance(clauses[2].ifs[0].ops[0], ast.Gt)


def check_shape(data, n, indices):
    assert type(data) is dict and set(data) == {"bundles", "shelves", "departures"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for i in indices:
            row = table[i]
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)


def invoice_total(data):
    # Price an individual order one book and one billable day at a time.
    total = 0
    for limit, postage, per_gram, delay in data["departures"]:
        for opening, receiving, picking, daily in data["shelves"]:
            for height, mass, quantity, hold in data["bundles"]:
                if height >= opening or mass >= limit:
                    continue
                cost = postage + receiving + mass * per_gram
                for _ in range(quantity):
                    cost += picking
                for _ in range(hold):
                    cost += daily
                for _ in range(delay):
                    cost += daily
                total += cost
    return total


def verify(data):
    result = direct(data)
    assert type(result) is int and result == invoice_total(data)
    return result


def exact_limits():
    # A 50 mm stack weighing 750 g excludes both equal limits. Two
    # matching slots and three matching departures give six separate quotes.
    fit = (70, 110, 40, 8)
    ship = (1000, 1300, 2, 1)
    data = {"bundles": ((50, 750, 2, 3),),
            "shelves": ((50, 110, 40, 8), fit, fit),
            "departures": ((750, 1300, 2, 1), ship, ship, ship)}
    assert verify(data) == 6 * 3022
    assert verify(dict(data, shelves=data["shelves"][:1])) == 0
    assert verify(dict(data, departures=data["departures"][:1])) == 0


def main():
    check_source()
    exact_limits()
    for seed in (-10**90 - 9, -31, -1, 0, 1, 2, 9, 40, 105, 2**138 + 17):
        for n in (1, 2, 3, 4, 5, 6, 7, 8, 11, 16):
            data = generate(seed, n)
            assert data == generate(seed, n)
            check_shape(data, n, range(n))
            total = verify(data)
            if n > 1:
                assert total > 0
            if n == 16:
                height = min(row[0] for row in data["shelves"])
                weight = min(row[0] for row in data["departures"])
                assert sum(h < height and g < weight
                           for h, g, _, _ in data["bundles"]) >= 2

    check_shape(generate(63, 8192), 8192, (0, 1, 4095, 8191))


if __name__ == "__main__":
    main()
