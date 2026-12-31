"""Verify the source and independently itemize tiny festival quotes."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import SOURCE, direct, generate


def syntax():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    routine, = (node for node in tree.body
                if isinstance(node, ast.FunctionDef) and node.name == "direct")
    result, = (node for node in routine.body if isinstance(node, ast.Return))
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    assert ast.dump(statement.value) == ast.dump(result.value)
    clauses = statement.value.args[0].generators
    assert tuple(clause.iter.id for clause in clauses) == ("bids", "pitches")
    condition, = clauses[1].ifs
    assert isinstance(condition.ops[0], ast.GtE)


def schema(data, n):
    assert type(data) is dict and set(data) == {"bids", "pitches"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1000000 for x in row)
            assert 1 <= row[0] <= 4
    assert all(1 <= days <= 4 and sockets <= width + 2
               for width, days, sockets, _ in data["bids"])
    # Each complete aisle has two offers that fit every applicant.
    anchors = sum(width == 4 for width, *_ in data["pitches"])
    assert anchors >= max(1, 2 * (n // 16))


def invoices(data):
    total_budget = 0
    total_charged = 0
    for capacity, setup, rent, per_outlet in data["pitches"]:
        for needed, days, outlets, budget in data["bids"]:
            if needed > capacity:
                continue
            total_budget += budget
            total_charged += setup
            for _ in range(days):
                total_charged += rent
                for _ in range(outlets):
                    total_charged += per_outlet
    return total_budget - total_charged


def check():
    syntax()
    # Three fitting quotes give gaps of 700, -4300 and 200 cents.
    test = {"bids": ((2, 2, 1, 12500), (3, 1, 0, 9200)),
            "pitches": ((2, 1100, 5000, 350), (3, 2000, 7000, 400))}
    assert direct(test) == invoices(test) == -3400
    copies = {key: (table[0],) * 2 for key, table in test.items()}
    assert direct(copies) == invoices(copies) == 2800

    mixed = False
    for seed in (-97, -1, 0, 1, 2, 31, 501, 99311):
        for n in (1, 2, 3, 4, 5, 7, 9, 15, 16, 17):
            data = generate(seed, n)
            schema(data, n)
            assert data == generate(seed, n)
            answer = direct(data)
            assert type(answer) is int and answer == invoices(data), (seed, n)
            fits = [sum(p[0] >= b[0] for p in data["pitches"]) for b in data["bids"]]
            assert min(fits) >= 1
            if n >= 16:
                assert min(fits) >= 2
                mixed |= min(fits) < max(fits)
    assert mixed
    assert generate(1, 16) != generate(2, 16)
    for n in (128, 8192):
        schema(generate(21, n), n)


if __name__ == "__main__":
    check()
