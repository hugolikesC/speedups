"""Check the static expression and count assignments on small deliveries."""

import ast
from itertools import combinations, product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import SOURCE, direct, generate


def check_formula():
    assert SOURCE.isascii() and len(SOURCE) <= 800
    assert not any(c.isspace() and c != " " for c in SOURCE)
    parsed = ast.parse(SOURCE)
    assert len(parsed.body) == 1 and isinstance(parsed.body[0], ast.Expr)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    result = function.body[-1]
    assert isinstance(result, ast.Return)
    assert ast.dump(parsed.body[0].value) == ast.dump(result.value)


def check_schema(data, n):
    assert type(data) is dict and set(data) == {"ramps", "gates", "cars", "boxes"}
    for rows in data.values():
        assert type(rows) is tuple and len(rows) == n
        indices = range(n) if n <= 64 else (0, 1, n // 2, n - 2, n - 1)
        for index in indices:
            row = rows[index]
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)


def count_choices(data):
    # Pick an unordered pair of physical cars, then choose which gets red.
    pairs = []
    for width, stocked, held, _ in data["cars"]:
        for pair in combinations(range(held, stocked), 2):
            pairs.append((width, pair))

    total = 0
    for box, gate, ramp in product(data["boxes"], data["gates"], data["ramps"]):
        if ramp[2] > box[0] or ramp[0] != gate[0]:
            continue
        for width, _ in pairs:
            if ramp[1] > width:
                total += 2 * len(range(box[2], box[1])) * gate[1] * ramp[3]
    return total


def check_examples():
    # One legal pair, two stripe assignments, three ramps, two gates and two boxes.
    data = {
        "ramps": ((11, 40, 500, 3),),
        "gates": ((12, 8, 2, 1), (11, 2, 1, 2)),
        "cars": ((40, 9, 0, 3), (39, 4, 2, 4), (38, 3, 2, 5)),
        "boxes": ((499, 8, 1, 6), (500, 3, 1, 7)),
    }
    assert direct(data) == count_choices(data) == 24
    data["ramps"] *= 2
    assert direct(data) == count_choices(data) == 48
    data["boxes"] = ((500, 2, 2, 1),)
    assert direct(data) == count_choices(data) == 0


def main():
    check_formula()
    check_examples()
    for seed in range(-6, 10):
        for n in range(1, 5):
            data = generate(seed, n)
            check_schema(data, n)
            assert data == generate(seed, n)
            answer = direct(data)
            assert type(answer) is int and answer > 0
            assert answer == count_choices(data)
            reordered = dict(data, gates=data["gates"][::-1], boxes=data["boxes"][::-1])
            assert direct(reordered) == answer
    for seed in (0, 1, 7483):
        data = generate(seed, 16)
        check_schema(data, 16)
        assert data == generate(seed, 16)
        families = [row[0] for row in data["ramps"]]
        assert any(families.count(m) >= 2 and sum(g[0] == m for g in data["gates"]) >= 2
                   for m in set(families))
        for n in (63, 513, 8192):
            check_schema(generate(seed, n), n)
    assert generate(1, 16) != generate(2, 16)
    print("Schema, static expression and small assignment counts agree.")


if __name__ == "__main__":
    main()
