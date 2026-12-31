"""Small exact comparisons with a layout-by-layout paper calculation."""

import ast
import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def check_source():
    assert type(SOURCE) is str and len(SOURCE) <= 800
    assert SOURCE.isascii() and SOURCE.isprintable()
    query = ast.parse(SOURCE, mode="eval").body
    function = ast.parse(inspect.getsource(direct)).body[0]
    result = function.body[-1]
    assert isinstance(result, ast.Return)
    assert ast.dump(query) == ast.dump(result.value)


def by_layout(data):
    lots = data["sleeves"]
    stands = data["stands"]
    total = 0
    for shift in range(len(lots)):
        for position, (home, copies, front, depth) in enumerate(lots):
            host, width, overlap, trim = stands[(position + shift) % len(stands)]
            if home == host:
                continue
            cut = trim + front + depth + front + depth + overlap + trim
            for _ in range(copies):
                total += cut * width
    return total


def check_tables(data, n, positions):
    assert type(data) is dict and set(data) == {"sleeves", "stands"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for i in positions:
            row = table[i]
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)
            assert min(row[1:]) > 0
    if n >= 2:
        assert data["sleeves"][0][0] != data["sleeves"][1][0]
    if n >= 16:
        # Two lots and two stands can form four eligible pairs.
        assert sum(row[0] == 110 for row in data["sleeves"][:16]) >= 2
        assert sum(row[0] == 120 for row in data["stands"][:16]) >= 2


def check():
    check_source()
    for seed in (-89, 0, 1, 7, 4967, 123456789):
        for n in (1, 2, 3, 4, 5, 7, 8, 9, 12, 15, 16, 17, 23):
            data = generate(seed, n)
            assert data == generate(seed, n)
            check_tables(data, n, range(n))
            answer = direct(data)
            assert type(answer) is int and answer == by_layout(data), (seed, n)

    # Known dimensions give a 364 mm cut for each of two sleeves.
    example = {"sleeves": ((110, 2, 150, 20),), "stands": ((120, 30, 20, 2),)}
    assert direct(example) == 21840
    example["stands"] = ((110, 30, 20, 2),)
    assert direct(example) == 0

    for n in (127, 512, 8192):
        data = generate(317, n)
        positions = (0, 1, 7, 8, n // 2, n - 1)
        check_tables(data, n, positions)
        repeated = generate(317, n)
        for name in data:
            assert all(data[name][i] == repeated[name][i] for i in positions)


if __name__ == "__main__":
    check()
