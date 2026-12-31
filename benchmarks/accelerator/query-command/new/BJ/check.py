"""Small independent checks for the stamp supplement workload."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import SOURCE, direct, generate


def check_source():
    assert SOURCE.isascii() and len(SOURCE) <= 800
    assert all(ch == " " or not ch.isspace() for ch in SOURCE)
    source_tree = ast.parse(SOURCE)
    assert len(source_tree.body) == 1
    statement = source_tree.body[0]
    assert isinstance(statement, ast.Expr)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (node for node in module.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    result, = (node for node in function.body if isinstance(node, ast.Return))
    assert ast.dump(statement.value) == ast.dump(result.value)


def checked_data(seed, n):
    data = generate(seed, n)
    assert data == generate(seed, n)
    assert type(data) is dict and tuple(data) == ("orders", "issues")
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)
    for i, (number, cutoff, copies, margin) in enumerate(data["orders"], 1):
        assert number == i and 1940 <= cutoff <= 2020
        assert 1 <= copies <= 6 and 1 <= margin <= 3
    for i, (number, year, designs, width) in enumerate(data["issues"], 1):
        assert number == i and 1926 <= year <= 2025
        assert 1 <= designs <= 6 and 19 <= width <= 50
    return data


def count_individual_mounts(data):
    length = 0
    for _, year, designs, width in data["issues"]:
        for _, cutoff, copies, margin in data["orders"]:
            if year <= cutoff:
                continue
            for _ in range(copies):
                for _ in range(designs):
                    length += margin + width + margin
    return length


def check_tiny():
    for seed in (-71, -1, 0, 1, 2, 93, 9041, 100003):
        for n in (1, 2, 3, 5, 8, 12, 16, 19):
            data = checked_data(seed, n)
            answer = direct(data)
            assert type(answer) is int and answer > 0
            assert answer == count_individual_mounts(data), (seed, n)
            if n >= 16:
                last = max(row[1] for row in data["orders"])
                assert sum(row[1] > last for row in data["issues"]) >= 2

    # Each of the two older orders needs two copies of each of two
    # two-design issues. A stamp issued in the cutoff year is already present.
    case = {
        "orders": ((1, 1960, 2, 3), (1, 1960, 2, 3), (2, 1961, 1, 2)),
        "issues": ((1, 1960, 4, 30), (2, 1961, 2, 24), (2, 1961, 2, 24)),
    }
    assert direct(case) == count_individual_mounts(case) == 480
    assert direct({"orders": ((1, 2020, 1, 1),), "issues": ((3, 2020, 1, 25),)}) == 0


if __name__ == "__main__":
    check_source()
    check_tiny()
    assert generate(1, 12) != generate(2, 12)
    for size in (127, 512, 8192):
        checked_data(47, size)
    print("64 small generated cases, two fixtures and generation checks passed")
