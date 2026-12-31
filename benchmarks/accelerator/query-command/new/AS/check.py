"""Local syntax, input and independent area checks."""

import ast
from collections import Counter
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


TABLES = ("batches", "rolls", "setups", "slots")


def check_source():
    assert 0 < len(SOURCE) <= 800 and all(" " <= c <= "~" for c in SOURCE)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    body = next(node.body for node in module.body
                if isinstance(node, ast.FunctionDef) and node.name == "direct")
    assert isinstance(body[-1], ast.Return)
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    assert ast.dump(statement.value) == ast.dump(body[-1].value)
    generator, = statement.value.args
    assert tuple(loop.iter.id for loop in generator.generators) == TABLES
    assert sum(1 for node in ast.walk(generator.elt)) <= 64


def check_schema(data, n):
    assert type(data) is dict and tuple(data) == TABLES
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        sample = table if n <= 128 else (table[0], table[n // 2], table[-1])
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)


def discarded_area(data):
    # Account for separate pieces of scrap, without subtracting finished
    # area from the overall area drawn from the roll.
    area = 0
    for slot, setup, roll, batch in product(*(data[k] for k in reversed(TABLES))):
        usable, full, grade, _ = roll
        width, height, copies, cut = batch
        if width > usable or full > slot[0] or grade != setup[0]:
            continue
        area += full * setup[1]
        area += full * slot[1]
        for _ in range(copies):
            area += height * (full - width)
            area += cut * full
    return area


def main():
    check_source()
    for seed in (-84, -1, 0, 1, 2, 9, 227, 4077, 2**64 + 1):
        for n in range(1, 7):
            data = generate(seed, n)
            check_schema(data, n)
            assert data == generate(seed, n)
            expected = discarded_area(data)
            got = direct(data)
            assert type(got) is int and got == expected and got > 0

        data = generate(seed, 16)
        check_schema(data, 16)
        counts = Counter(row[2] for row in data["rolls"])
        assert counts == Counter(row[0] for row in data["setups"])
        assert max(counts.values()) >= 2
        # Recover each recorded run to ensure its scenario remains feasible.
        setups = {row[3]: row for row in data["setups"]}
        slots = {row[3]: row for row in data["slots"]}
        for usable, full, grade, serial in data["rolls"]:
            assert data["batches"][serial - 1][0] <= usable <= full
            assert grade == setups[serial][0]
            assert full <= slots[serial][0]

    # Both exact width boundaries pass. The narrower machine fits only
    # the usable strip. Repeated valid records count independently.
    data = {
        "batches": ((420, 594, 2, 6),),
        "rolls": ((420, 432, 2, 9), (419, 432, 2, 10)),
        "setups": ((2, 300, 3, 1), (2, 300, 3, 1), (3, 300, 3, 2)),
        "slots": ((432, 100, 8000, 1), (420, 100, 8000, 2)),
    }
    assert direct(data) == discarded_area(data) == 2 * 192240
    data["slots"] = data["slots"][1:]
    assert direct(data) == discarded_area(data) == 0
    check_schema(generate(38, 128), 128)
    check_schema(generate(39, 8192), 8192)


if __name__ == "__main__":
    main()
