"""Check the source expression and calculate small proof runs independently."""

import ast
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def check_expression():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (node for node in module.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    result, = (node for node in function.body if isinstance(node, ast.Return))
    expression = ast.parse(SOURCE, mode="eval").body
    assert ast.dump(result.value) == ast.dump(expression)
    assert isinstance(expression, ast.Call) and expression.func.id == "sum"
    query, = expression.args
    assert isinstance(query, ast.GeneratorExp)
    assert [g.iter.id for g in query.generators] == ["patterns", "papers", "setups"]
    assert [len(g.ifs) for g in query.generators] == [0, 1, 1]


def check_tables(data, n):
    assert type(data) is dict and set(data) == {"patterns", "papers", "setups"}
    assert all(type(name) is str for name in data)
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)
    stock = Counter(row[2] for row in data["papers"])
    tools = Counter(row[0] for row in data["setups"])
    assert stock.keys() == tools.keys()
    if n >= 16:
        assert any(stock[key] >= 2 and tools[key] >= 2 for key in stock)


def by_stock(data):
    # Count production and calibration passes separately for each stock.
    runs = {}
    for grade, passes, extra, _ in data["setups"]:
        previous, calibration = runs.get(grade, (0, 0))
        runs[grade] = previous + passes, calibration + passes * extra

    total = 0
    for width, length, grade, _ in data["papers"]:
        copies_to_score = extra_to_score = 0
        for minimum, folds, strips, copies in data["patterns"]:
            if length >= minimum:
                copies_to_score += folds * strips * copies
                extra_to_score += folds
        passes, calibration = runs.get(grade, (0, 0))
        total += width * (copies_to_score * passes + extra_to_score * calibration)
    return total


def check():
    check_expression()
    boundary = {
        "patterns": ((100, 3, 2, 1), (200, 4, 1, 2), (500, 7, 2, 2)),
        "papers": ((20, 100, 5, 1), (30, 240, 9, 2), (40, 80, 5, 3)),
        "setups": ((5, 1, 0, 1), (5, 2, 1, 2), (9, 1, 1, 3)),
    }
    # Exact fit costs 120 + 360 mm. The longer format costs 270 + 360 mm.
    assert direct(boundary) == by_stock(boundary) == 1110
    for seed in (-7, 0, 1, 2, 71, 91001):
        for n in (1, 2, 3, 4, 5, 6, 9, 12, 16, 21, 32):
            data = generate(seed, n)
            check_tables(data, n)
            assert data == generate(seed, n)
            answer = direct(data)
            assert type(answer) is int and answer == by_stock(data) > 0
    for n in (128, 512, 8192):
        check_tables(generate(7, n), n)


if __name__ == "__main__":
    check()
