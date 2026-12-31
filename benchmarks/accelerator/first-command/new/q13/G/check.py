"""Check source fidelity and music stand heights from absolute dimensions."""

import ast
import inspect
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def check_source():
    assert type(SOURCE) is str and 0 < len(SOURCE) <= 800
    assert SOURCE.isascii() and SOURCE.isprintable()
    expression = ast.parse(SOURCE, mode="eval").body
    definition = ast.parse(inspect.getsource(direct)).body[0]
    statement = definition.body[-1]
    assert isinstance(statement, ast.Return)
    assert ast.dump(expression) == ast.dump(statement.value)
    clauses = expression.args[0].generators
    assert [clause.iter.id for clause in clauses] == ["bases", "posts", "desks"]
    assert all(not clause.ifs for clause in clauses)


def checked(seed, n):
    data = generate(seed, n)
    if n <= 12:
        assert data == generate(seed, n)
    assert type(data) is dict and set(data) == {"bases", "posts", "desks"}
    assert all(type(name) is str for name in data)
    for name, nominal, jigs, tolerance in (
        ("bases", 200, 6, 3), ("posts", 930, 9, 5), ("desks", 130, 5, 3)
    ):
        table = data[name]
        assert type(table) is tuple and len(table) == n
        sample = table if n <= 12 else (table[0], table[n // 2], table[-1])
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)
            jig, pieces, length, error = row
            assert 1 <= jig <= jigs and 1 <= pieces <= 24
            assert length - nominal == error and abs(error) <= tolerance
    return data


def measured(data):
    # Count physical trios by ledge height using only measured lengths.
    frequencies = {}
    for b, p, d in product(data["bases"], data["posts"], data["desks"]):
        pivot = b[2] + p[2]
        ledge = pivot - d[2]
        frequencies[ledge] = frequencies.get(ledge, 0) + b[1] * p[1] * d[1]
    return sum(count * (height - 1000) ** 2 for height, count in frequencies.items())


def check_hand_case():
    stock = {
        "bases": ((1, 2, 201, 1), (2, 1, 198, -2)),
        "posts": ((2, 1, 929, -1), (2, 2, 929, -1)),
        "desks": ((3, 2, 129, -1), (3, 2, 129, -1)),
    }
    # 24 trios one millimeter high and 12 trios two millimeters low.
    assert measured(stock) == direct(stock) == 72


if __name__ == "__main__":
    check_source()
    check_hand_case()
    for seed in (-96, 0, 1, 2, 73, 2**47 + 19, 2**63 - 1):
        for n in (1, 2, 3, 4, 5, 7, 9, 12):
            stock = checked(seed, n)
            actual = direct(stock)
            assert type(actual) is int and actual == measured(stock)
    assert generate(5, 16) != generate(6, 16)
    for n in (64, 257, 8192):
        checked(12, n)
