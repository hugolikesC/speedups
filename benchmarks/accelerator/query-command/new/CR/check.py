"""Check the published expression, generated tables and physical units."""

import ast
from collections import Counter
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


NAMES = ("trials", "layouts", "rolls", "coatings")


def check_source():
    text = workload.SOURCE
    assert type(text) is str and 0 < len(text) <= 800
    assert all(" " <= ch <= "~" for ch in text)
    statement, = ast.parse(text).body
    assert isinstance(statement, ast.Expr)
    published = statement.value
    assert isinstance(published, ast.Call) and published.func.id == "sum"
    loop, = published.args
    assert isinstance(loop, ast.GeneratorExp)
    assert tuple(clause.iter.id for clause in loop.generators) == NAMES
    assert [len(clause.ifs) for clause in loop.generators] == [0, 1, 1, 1]

    module = ast.parse(Path(workload.__file__).read_text(encoding="utf-8"))
    direct, = [node for node in module.body
               if isinstance(node, ast.FunctionDef) and node.name == "direct"]
    returned, = [node for node in direct.body if isinstance(node, ast.Return)]
    assert ast.dump(published) == ast.dump(returned.value)


def check_schema(data, n):
    assert type(data) is dict and set(data) == set(NAMES)
    sample = range(n) if n < 8192 else (0, 1, n // 2, n - 2, n - 1)
    for name in NAMES:
        records = data[name]
        assert type(records) is tuple and len(records) == n
        for i in sample:
            row = records[i]
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)


def independent(data):
    # Account for the mass of the full stock and the occupied rectangle
    # separately, then subtract the two totals once at the end.
    purchased = occupied = 0
    for ticket, marker, stock, recipe in product(*(data[k] for k in NAMES)):
        model, copies, _, _ = ticket
        style, required, length, _ = marker
        available, fabric, plain, _ = stock
        substrate, added, _, _ = recipe
        if style != model or fabric != substrate or required > available:
            continue
        span = copies * length
        full = available * span
        used = required * span
        purchased += full * plain + full * added
        occupied += used * plain + used * added
    return purchased - occupied


def check_sharing(data):
    for left, field, right in (("trials", 0, "layouts"), ("rolls", 1, "coatings")):
        a = Counter(row[field] for row in data[left])
        b = Counter(row[0] for row in data[right])
        assert a.keys() == b.keys()
        assert min(a.values()) >= 2 and min(b.values()) >= 2
    available = [row[0] for row in data["rolls"]]
    widest = max(row[1] for row in data["layouts"])
    assert min(available) < widest
    assert sum(width >= widest for width in available) >= 2


def main():
    check_source()
    example = {
        "trials": ((12, 2, 0, 1), (12, 3, 2, 2), (5, 1, 0, 3)),
        "layouts": ((12, 1200, 1050, 1), (12, 1400, 900, 2), (4, 1000, 1000, 3)),
        "rolls": ((1400, 4, 55, 1), (1100, 4, 67, 2), (1500, 8, 73, 3)),
        "coatings": ((4, 5, 2, 1), (4, 7, 8, 2), (3, 7, 9, 3)),
    }
    # Five copies leave a 200 mm strip for each of two finishes.
    assert independent(example) == workload.direct(example) == 128100000
    for seed in (-61, -1, 0, 1, 8, 1729, 918273, 2**45 + 7):
        for n in (1, 2, 3, 4, 5, 6, 8):
            data = workload.generate(seed, n)
            check_schema(data, n)
            assert data == workload.generate(seed, n)
            result = workload.direct(data)
            assert type(result) is int and result == independent(data) and result > 0
        for n in (16, 37, 129):
            data = workload.generate(seed, n)
            check_schema(data, n)
            check_sharing(data)
    check_schema(workload.generate(4321, 8192), 8192)


if __name__ == "__main__":
    main()
