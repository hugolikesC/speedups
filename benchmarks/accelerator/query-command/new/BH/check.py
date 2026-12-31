"""Check the syntax, generator and invoice totals on small examples."""

import ast
from collections import Counter
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import SOURCE, direct, generate


TABLES = ("lots", "pickups", "deliveries", "appointments")


def check_source():
    assert len(SOURCE) <= 800 and SOURCE.isascii()
    assert all(ch == " " or not ch.isspace() for ch in SOURCE)
    program = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    routine, = (node for node in program.body
                if isinstance(node, ast.FunctionDef) and node.name == "direct")
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    result, = (node for node in routine.body if isinstance(node, ast.Return))
    assert ast.dump(statement.value) == ast.dump(result.value)
    generator = statement.value.args[0]
    assert tuple(clause.iter.id for clause in generator.generators) == TABLES


def check_tables(data, n):
    assert type(data) is dict and tuple(data) == TABLES
    for rows in data.values():
        assert type(rows) is tuple and len(rows) == n
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
        assert {row[3] for row in rows} == set(range(1, n + 1))
    if n >= 16:
        frequencies = [Counter(row[0] for row in rows) for rows in data.values()]
        assert len(frequencies[0]) >= 2
        for counts in frequencies:
            assert counts.keys() == frequencies[0].keys()
            assert min(counts.values()) >= 2


def invoices(data):
    # Start with a receiving slot and itemize each charge independently.
    total = 0
    for receipt, dispatch, load, collection in product(
        data["appointments"], data["deliveries"], data["lots"], data["pickups"]
    ):
        receiver, handling, rebate, _ = receipt
        sender, quantity, preparation, _ = load
        if receiver == sender:
            continue
        if (collection[0], dispatch[0]) != (sender, receiver):
            continue
        first_leg = collection[1] + quantity * collection[2]
        last_leg = dispatch[1] + quantity * dispatch[2]
        intake = handling - quantity * rebate
        total += preparation + first_leg + last_leg + intake
    return total


def check_examples():
    # The larger rebate makes this transfer a credit. Local trips are excluded.
    data = {
        "lots": ((17, 96, 120, 1), (17, 96, 120, 2)),
        "pickups": ((17, 485, 2, 1), (18, 485, 2, 2)),
        "deliveries": ((17, 530, 2, 1), (18, 530, 2, 2)),
        "appointments": ((17, 100, 20, 1), (18, 100, 20, 2)),
    }
    assert direct(data) == invoices(data) == -602
    data["appointments"] = ((17, 100, 20, 1), (17, 100, 20, 2))
    assert direct(data) == invoices(data) == 0

    for seed in (-24, -1, 0, 1, 2, 37, 109, 123456789):
        for n in range(1, 9):
            data = generate(seed, n)
            assert data == generate(seed, n)
            check_tables(data, n)
            actual = direct(data)
            assert type(actual) is int and actual == invoices(data), (seed, n)
            if n == 1:
                assert actual == 0
    # Include a network with more than two stores in the invoice check.
    network = generate(457, 16)
    check_tables(network, 16)
    assert direct(network) == invoices(network)
    for n in (257, 8192):
        check_tables(generate(457, n), n)


if __name__ == "__main__":
    check_source()
    check_examples()
