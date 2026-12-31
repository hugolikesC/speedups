"""Check the comprehension and enumerate physical choices on tiny inventories."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import SOURCE, direct, generate


def check_source():
    assert SOURCE.isascii() and len(SOURCE) <= 800 and "\n" not in SOURCE
    module = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    function, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    statement = function.body[-1]
    assert isinstance(statement, ast.Return)
    assert ast.dump(statement.value) == ast.dump(ast.parse(SOURCE, mode="eval").body)


def inventory(seed, n):
    data = generate(seed, n)
    assert data == generate(seed, n)
    assert type(data) is dict and set(data) == {"trays", "racks"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and 0 <= v <= 1_000_000 for v in row)
    for width, stacks, size, loose in data["trays"]:
        assert width > 0 and stacks > 0 and loose < size
    for opening, levels, columns, occupied in data["racks"]:
        assert opening > 0 and occupied < levels * columns
    if n >= 2:
        assert sum(row[0] == 325 for row in data["trays"]) >= n // 2
        assert sum(row[0] == 340 for row in data["racks"]) >= n // 2
    return data


def physical_choices(data):
    stock = []
    for width, stacks, size, loose in data["trays"]:
        for _ in range(stacks):
            stock.extend([width] * size)
        stock.extend([width] * loose)
    slots = []
    for opening, levels, columns, occupied in data["racks"]:
        for level in range(levels):
            for column in range(columns):
                if level * columns + column >= occupied:
                    slots.append(opening)
    return sum(opening - width >= 1 for opening in slots for width in stock)


def check():
    check_source()
    cases = 0
    for seed in (-19, -1, 0, 1, 7, 29, 85, 2**48 + 9):
        for n in range(1, 9):
            data = inventory(seed, n)
            answer = direct(data)
            assert type(answer) is int and answer == physical_choices(data)
            assert n == 1 or answer > 0
            cases += 1
    for opening, expected in ((324, 0), (325, 0), (326, 28)):
        data = {"trays": ((325, 1, 6, 1),) * 2, "racks": ((opening, 5, 2, 9),) * 2}
        assert direct(data) == physical_choices(data) == expected
        cases += 1
    for n in (16, 8192):
        inventory(43, n)
    print(f"Matching syntax trees, {cases} small queries, generation checks through 8192")


if __name__ == "__main__":
    check()
