"""Check the public expression, the generator and physical placement counts."""

import ast
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def check_source():
    assert type(SOURCE) is str and SOURCE.isascii() and len(SOURCE) <= 800
    assert SOURCE.splitlines() == [SOURCE]
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (node for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    returned, = (node.value for node in ast.walk(function) if isinstance(node, ast.Return))
    expression = ast.parse(SOURCE, mode="eval").body
    assert ast.dump(returned) == ast.dump(expression)


def check_shape(data, n):
    assert type(data) is dict and set(data) == {"orders", "modules", "trims", "offcuts"}
    for rows in data.values():
        assert type(rows) is tuple and len(rows) == n
        sample = rows if n <= 32 else (rows[0], rows[n // 2], rows[-1])
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)


def physical_count(data):
    # Expand actual objects on tiny examples. A valid right endpoint is
    # any whole millimetre from the blank length through the end of the rail.
    cabinets = []
    for design, count, _, _ in data["orders"]:
        cabinets.extend([design] * count)
    units = []
    for design, style, copies, _ in data["modules"]:
        units.extend([style] * copies * cabinets.count(design))
    blanks = []
    for style, length, copies, _ in data["trims"]:
        blanks.extend([length] * copies * units.count(style))
    pieces = []
    for _, clear, count, _ in data["offcuts"]:
        pieces.extend([clear] * count)
    return sum(len(range(length, clear + 1)) for length in blanks for clear in pieces)


def check_boundaries():
    data = {"orders": ((7, 2, 1, 0),), "modules": ((7, 3, 3, 0),),
            "trims": ((3, 500, 2, 0),), "offcuts": ()}
    for clear, expected in ((499, 0), (500, 48), (501, 96)):
        data["offcuts"] = ((0, clear, 4, 0),)
        assert direct(data) == expected == physical_count(data)
    data["modules"] = ((8, 3, 3, 0),)
    assert direct(data) == physical_count(data) == 0
    data["modules"] = ((7, 4, 3, 0),)
    assert direct(data) == physical_count(data) == 0


def main():
    check_source()
    check_boundaries()
    for seed in (-537, 0, 1, 2, 10, 93, 141, 83917):
        for n in (1, 2, 3, 4, 5, 6, 7, 8, 16):
            data = generate(seed, n)
            check_shape(data, n)
            assert data == generate(seed, n)
            total = direct(data)
            assert type(total) is int and total == physical_count(data) and total > 0
            if n >= 16:
                for left, a, right, b in (("orders", 0, "modules", 0),
                                          ("modules", 1, "trims", 0)):
                    first = Counter(row[a] for row in data[left])
                    second = Counter(row[b] for row in data[right])
                    assert any(first[key] > 1 and second[key] > 1 for key in first)
    for n in (127, 512, 8192):
        check_shape(generate(73, n), n)


if __name__ == "__main__":
    main()
