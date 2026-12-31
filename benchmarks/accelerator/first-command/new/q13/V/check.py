"""Check the published query against individually unpacked stock."""

import ast
from bisect import bisect_left
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def check_source():
    assert SOURCE.isascii() and len(SOURCE) <= 800
    assert SOURCE.isprintable() and SOURCE == SOURCE.strip()
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    definition, = (item for item in module.body
                   if isinstance(item, ast.FunctionDef) and item.name == "direct")
    returned, = (node for node in ast.walk(definition) if isinstance(node, ast.Return))
    expression, = ast.parse(SOURCE).body
    assert isinstance(expression, ast.Expr)
    assert ast.dump(expression.value) == ast.dump(returned.value)


def check_data(data, n):
    assert type(data) is dict and set(data) == {"bakes", "cartons"}
    assert all(type(name) is str for name in data)
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)
            size, bundles, units, losses = row
            assert 50 <= size <= 95 and size % 5 == 0
            assert bundles > 0 and units > 0 and 0 <= losses < bundles * units


def unpack(lots):
    pieces = []
    for size, bundles, units, losses in lots:
        lot = []
        for _ in range(bundles):
            lot.extend([size] * units)
        pieces.extend(lot[losses:])
    return pieces


def verify(data):
    cake_heights = sorted(unpack(data["bakes"]))
    total = 0
    for depth in unpack(data["cartons"]):
        # The insertion point before equal heights excludes all lid contacts.
        total += bisect_left(cake_heights, depth)
    answer = direct(data)
    assert type(answer) is int and answer == total
    return answer


def check():
    check_source()
    # The three usable carton groups contribute 0, 4 * 7 and 3 * 12.
    hand = {
        "bakes": ((60, 2, 4, 1), (65, 2, 3, 1), (70, 2, 4, 0)),
        "cartons": ((60, 1, 3, 0), (65, 1, 5, 1), (70, 2, 2, 1)),
    }
    assert verify(hand) == 64
    assert verify({"bakes": ((60, 1, 1, 0),), "cartons": ((60, 1, 1, 0),)}) == 0
    repeated = {"bakes": ((55, 2, 2, 1),) * 3, "cartons": ((60, 3, 2, 1),) * 3}
    assert verify(repeated) == 135

    cases = 0
    for seed in (-23, 0, 1, 5, 12, 43, 109, 2**62 + 3):
        for n in (1, 2, 3, 4, 5, 7, 9, 12, 16):
            data = generate(seed, n)
            check_data(data, n)
            answer = verify(data)
            assert n == 1 or answer > 0
            assert data == generate(seed, n)
            cases += 1
    assert cases == 72
    assert generate(1, 16) != generate(2, 16)

    # For larger inputs inspect only the generated tables.
    for n in (37, 257, 8192):
        data = generate(81, n)
        check_data(data, n)
        assert generate(81, n) == data
        assert sum(row[0] <= 65 for row in data["bakes"]) >= n // 2
        assert sum(row[0] >= 75 for row in data["cartons"]) >= n // 2


if __name__ == "__main__":
    check()
