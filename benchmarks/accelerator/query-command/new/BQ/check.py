"""Verify the expression, fixture data and per-rail print quantities."""

import ast
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def check_expression():
    assert SOURCE.isascii() and len(SOURCE) <= 800
    assert all(c == " " or not c.isspace() for c in SOURCE)
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    tree = ast.parse(Path(__file__).with_name("workload.py").read_text(encoding="utf-8"))
    fn, = (node for node in tree.body if isinstance(node, ast.FunctionDef)
           and node.name == "direct")
    assert isinstance(fn.body[-1], ast.Return)
    assert ast.dump(statement.value) == ast.dump(fn.body[-1].value)
    query = statement.value
    assert query.func.id == "sum" and not query.keywords
    gen, = query.args
    assert isinstance(gen, ast.GeneratorExp)
    first, second = gen.generators
    assert (first.iter.id, second.iter.id) == ("sections", "inserts")
    assert not first.ifs and len(second.ifs) == 1
    assert isinstance(second.ifs[0].ops[0], ast.Eq)


def validate(data, n):
    assert type(data) is dict and set(data) == {"sections", "inserts"}
    for rows in data.values():
        assert type(rows) is tuple and len(rows) == n
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    heights = {101: 25, 238: 32, 421: 38, 804: 42, 2154: 50, 6107: 60}
    installed = set()
    for bays, rails, code, closed in data["sections"]:
        assert 1 <= bays <= 12 and 3 <= rails <= 8 and code in heights
        assert 0 <= closed <= 3 and closed < bays * rails
        installed.add(code)
    for width, height, copies, code in data["inserts"]:
        assert code in installed and height == heights[code]
        assert width in (90, 100, 120, 150, 180, 210, 250, 300)
        assert 1 <= copies <= 5 and copies * width <= 900


def paper_by_rail(data):
    # Account for blocked rails one at a time, then issue each physical
    # insert on each remaining rail. Only used on tiny sections.
    area = 0
    for width, height, copies, code in data["inserts"]:
        for bays, rails, fixture, closed in data["sections"]:
            if fixture != code:
                continue
            for _ in range(bays):
                for _ in range(rails):
                    if closed:
                        closed -= 1
                    else:
                        for _ in range(copies):
                            area += width * height
    return area


def hand_example():
    data = {"sections": ((2, 3, 101, 1), (1, 4, 101, 2), (1, 3, 238, 1)),
            "inserts": ((100, 25, 2, 101), (150, 25, 1, 101), (100, 32, 3, 238))}
    # Seven rails receive 8750 square millimetres each, two receive 9600.
    assert direct(data) == paper_by_rail(data) == 80450
    data["inserts"] = ((100, 25, 2, 101),) * 3
    assert direct(data) == 105000
    data["inserts"] = ((100, 60, 3, 6107),) * 3
    assert direct(data) == 0


if __name__ == "__main__":
    check_expression()
    hand_example()
    for seed in (*range(-5, 6), 2**89 + 71):
        for n in range(1, 6):
            data = generate(seed, n)
            validate(data, n)
            assert data == generate(seed, n)
            answer = direct(data)
            assert type(answer) is int and answer == paper_by_rail(data) > 0
    for seed in (0, 1, 37):
        data = generate(seed, 16)
        validate(data, 16)
        a = Counter(row[2] for row in data["sections"])
        b = Counter(row[3] for row in data["inserts"])
        assert any(a[key] > 1 and b[key] > 1 for key in a)
    validate(generate(41, 8192), 8192)
