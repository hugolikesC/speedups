"""Validate the static query and compare small jobs with per-copy ledgers."""

import ast
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def check_source():
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    literal, = (n.value for n in module.body if isinstance(n, ast.Assign)
                and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "SOURCE")
    assert isinstance(literal, ast.Constant) and literal.value == SOURCE
    assert SOURCE.isascii() and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    function, = (n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == "direct")
    returned, = (n.value for n in ast.walk(function) if isinstance(n, ast.Return))
    expression = ast.parse(SOURCE, mode="eval").body
    assert ast.dump(returned) == ast.dump(expression)
    assert isinstance(expression, ast.Call) and expression.func.id == "sum"
    generator, = expression.args
    assert isinstance(generator, ast.GeneratorExp)
    first, second = generator.generators
    assert (first.iter.id, second.iter.id) == ("stock", "consignments")
    assert not first.ifs and len(second.ifs) == 1
    assert isinstance(second.ifs[0].ops[0], ast.Eq)


def validate(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and set(data) == {"stock", "consignments"}
    assert data == generate(seed, n)
    for rows in data.values():
        assert type(rows) is tuple and len(rows) == n
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 10**6 for x in row)
        assert len({(r[0], r[1]) for r in rows}) == n
    for lot, location, regular, reduced in data["stock"]:
        assert location in (1, 2) and min(regular, reduced) >= 0 and regular + reduced > 0
    for payee, lot, regular, reduced in data["consignments"]:
        assert regular > reduced > 0
    bins = Counter(row[0] for row in data["stock"])
    owners = Counter(row[1] for row in data["consignments"])
    assert bins.keys() & owners.keys()
    assert max(bins.values()) <= 2 and max(owners.values()) <= 2
    if n >= 16:
        assert any(bins[key] == owners[key] == 2 for key in bins)
    return data


def ledger(data):
    rates = {}
    for owner, lot, full, marked in data["consignments"]:
        rates.setdefault(lot, []).append((owner, (full, marked)))
    cents = Counter()
    for lot, location, regular, reduced in data["stock"]:
        for grade, quantity in enumerate((regular, reduced)):
            for _ in range(quantity):
                for owner, prices in rates.get(lot, ()):
                    cents[owner] += prices[grade]
    return sum(cents.values())


def main():
    check_source()
    example = {
        "stock": ((111, 1, 2, 1), (111, 2, 3, 0), (222, 1, 0, 2), (333, 1, 1, 2)),
        "consignments": ((5, 111, 650, 450), (6, 111, 350, 200),
                         (9, 222, 1200, 700), (7, 444, 800, 420)),
    }
    assert direct(example) == ledger(example) == 5*1000 + 650 + 2*700
    for seed in (0, 1, -80, 1491, 123456789, 2**90 + 37):
        for n in (*range(1, 21), 31, 48, 64, 97):
            data = validate(seed, n)
            answer = direct(data)
            assert type(answer) is int and answer == ledger(data), (seed, n)
    # Only deterministic generation and linear schema checks at full size.
    validate(-791, 8192)
    print("Passed source, hand ledger, 144 tiny jobs and full-size generation checks")


if __name__ == "__main__":
    main()
