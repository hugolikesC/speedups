"""Independent area accounting and checks on the two generated tables."""

import ast
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def check_source():
    assert type(SOURCE) is str and SOURCE.isascii() and SOURCE.isprintable()
    assert len(SOURCE) <= 800
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    func, = (node for node in module.body
             if isinstance(node, ast.FunctionDef) and node.name == "direct")
    returned, = (node for node in func.body if isinstance(node, ast.Return))
    expression = ast.parse(SOURCE, mode="eval").body
    assert ast.dump(expression) == ast.dump(returned.value)
    assert expression.func.id == "sum"
    gen, = expression.args
    first, second = gen.generators
    assert (first.iter.id, second.iter.id) == ("covers", "upholstery")
    assert not first.ifs
    condition, = second.ifs
    assert len(condition.ops) == 1 and isinstance(condition.ops[0], ast.Eq)


def area_by_style(data):
    # Charge the panel face, two side strips, two end strips and four corners.
    patterns = {}
    for style, width, height, copies in data["covers"]:
        totals = patterns.setdefault(style, [0, 0, 0, 0])
        totals[0] += width * height * copies
        totals[1] += 2 * height * copies
        totals[2] += 2 * width * copies
        totals[3] += 4 * copies
    area = 0
    for quantity, style, side, end in data["upholstery"]:
        if style in patterns:
            face, sides, ends, corners = patterns[style]
            area += quantity * (face + sides * side + ends * end + corners * side * end)
    return area


def check_data(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and data.keys() == {"covers", "upholstery"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 1 <= x <= 1000000 for x in row)
    if n == 8192:
        return
    assert data == generate(seed, n)
    patterns = Counter(row[0] for row in data["covers"])
    orders = Counter(row[1] for row in data["upholstery"])
    assert orders.keys() <= patterns.keys()
    assert all(1 <= k <= 7 for k in patterns.values())
    if n >= 16:
        assert len(patterns) > 1
        assert any(patterns[k] > 1 and orders[k] > 1 for k in orders)
    if n <= 41:
        actual = direct(data)
        assert type(actual) is int and actual == area_by_style(data)


def main():
    check_source()
    example = {
        "covers": ((20, 100, 80, 1), (20, 40, 20, 2), (21, 120, 50, 3)),
        "upholstery": ((2, 20, 5, 10), (1, 20, 0, 5), (3, 99, 1, 1)),
    }
    assert direct(example) == area_by_style(example) == 30000 + 11400
    for seed in (0, 1, -7, 31, 709, 2**60 + 3):
        for n in (1, 2, 3, 5, 7, 8, 9, 15, 16, 24, 41, 128, 513):
            check_data(seed, n)
    check_data(43, 8192)


if __name__ == "__main__":
    main()
