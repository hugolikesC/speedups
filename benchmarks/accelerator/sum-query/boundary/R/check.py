"""Check the source, data contract and costs of the two purchasing options."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import SOURCE, direct, generate


def source_check():
    assert type(SOURCE) is str and SOURCE.isascii() and SOURCE.isprintable()
    assert 0 < len(SOURCE) <= 800
    statement, = ast.parse(SOURCE).body
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    fn, = (node for node in module.body if isinstance(node, ast.FunctionDef)
           and node.name == "direct")
    result, = (node for node in fn.body if isinstance(node, ast.Return))
    assert ast.dump(statement.value) == ast.dump(result.value)
    call = statement.value
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    body, = call.args
    assert isinstance(body, ast.GeneratorExp)
    first, second = body.generators
    assert (first.iter.id, second.iter.id) == ("rooms", "mats")
    assert not first.ifs and len(second.ifs) == 1
    assert isinstance(second.ifs[0].ops[0], ast.Lt)


def schema(data, n):
    assert type(data) is dict and set(data) == {"rooms", "mats"}
    indices = range(n) if n <= 32 else (0, 1, 7, n // 2, n - 1)
    for rows in data.values():
        assert type(rows) is tuple and len(rows) == n
        for i in indices:
            row = rows[i]
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 < x <= 1000000 for x in row)


def separate_bills(data):
    paper = purchases = cleaning = pickups = 0
    for space, seats, services, unit_price in data["rooms"]:
        for width, price, wash, collect in data["mats"]:
            if space - width < 1:
                continue
            settings = seats * services
            paper += unit_price * settings
            purchases += price * seats
            cleaning += wash * settings
            pickups += collect * settings
    return paper - (purchases + cleaning + pickups)


def main():
    source_check()
    # A flush mat is excluded. The smaller one saves 8000 cents in one
    # room and loses 2200 in the other.
    example = {
        "rooms": ((450, 20, 50, 30), (425, 10, 20, 23)),
        "mats": ((450, 200, 10, 2), (400, 400, 10, 4)),
    }
    assert direct(example) == separate_bills(example) == 5800
    for seed in (-902, -1, 0, 1, 2, 7, 1034, 2**60):
        for n in (1, 2, 3, 4, 5, 7, 8, 9, 15, 16, 23):
            data = generate(seed, n)
            assert data == generate(seed, n)
            schema(data, n)
            actual = direct(data)
            assert type(actual) is int and actual == separate_bills(data)
            if n >= 2:
                assert any(w[0] < r[0] for r in data["rooms"] for w in data["mats"])
            if n >= 16:
                matches = [sum(room[0] > mat[0] for room in data["rooms"])
                           for mat in data["mats"]]
                assert matches.count(n) >= 2 and min(matches) < max(matches)
    for n in (100, 1024, 8192):
        schema(generate(39, n), n)
    print("OK")


if __name__ == "__main__":
    main()
