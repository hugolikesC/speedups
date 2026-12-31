"""Static query checks and small independent wheelset logs."""

import ast
import builtins
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def arithmetic(node, names):
    if isinstance(node, ast.Subscript):
        assert node.value.id in names
        assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
        return 1, 1, 1
    assert isinstance(node, ast.BinOp)
    assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, b, c = arithmetic(node.left, names)
    d, e, f = arithmetic(node.right, names)
    return 1 + a + d, 1 + max(b, e), c * f if isinstance(node.op, ast.Mult) else c + f


def check_source():
    module = ast.parse(Path(__file__).with_name("workload.py").read_text(encoding="utf-8"))
    source = next(x for x in module.body if isinstance(x, ast.Assign)
                  and x.targets[0].id == "SOURCE")
    assert isinstance(source.value, ast.Constant) and source.value.value == SOURCE
    assert len(SOURCE) <= 800 and all(32 <= ord(c) < 127 for c in SOURCE)
    parsed = ast.parse(SOURCE).body
    assert len(parsed) == 1 and isinstance(parsed[0], ast.Expr)
    call = parsed[0].value
    fn = next(x for x in module.body if isinstance(x, ast.FunctionDef) and x.name == "direct")
    assert isinstance(fn.body[-1], ast.Return)
    assert ast.dump(fn.body[-1].value) == ast.dump(call)
    assert call.func.id == "sum" and len(call.args) == 1 and not call.keywords
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 4
    names = set()
    for i, clause in enumerate(gen.generators):
        for name in (clause.target.id, clause.iter.id):
            assert name.isascii() and name[0].isalpha()
            assert name not in names and name not in vars(builtins)
            names.add(name)
        assert len(clause.ifs) == (1 if i else 0)
        for test in clause.ifs:
            assert len(test.ops) == 1 and isinstance(test.ops[0], ast.Eq)
    nodes, depth, terms = arithmetic(gen.elt, {c.target.id for c in gen.generators})
    assert nodes <= 64 and depth <= 16 and terms <= 12


def shape(data, n, indices):
    assert type(data) is dict and set(data) == {"sessions", "sections", "rosters", "models"}
    for rows in data.values():
        assert type(rows) is tuple and len(rows) == n
        for i in indices:
            row = rows[i]
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    for i in indices:
        assert data["rosters"][i][2] > data["rosters"][i][3] >= 0
        assert data["sections"][i][3] >= data["sections"][i][2] > 0
        assert data["sessions"][i][2] + data["sessions"][i][3] > 0


def log_distance(data):
    # Trace each lap, then give every wheelset on each working carriage
    # its own copy of the distance recorded by the train odometer.
    assert max(map(len, data.values())) <= 16
    result = 0
    for train, layout, inside, outside in data["sessions"]:
        distance = 0
        for lane, laps in ((2, inside), (3, outside)):
            for _ in range(laps):
                for track in data["sections"]:
                    if track[0] == layout:
                        distance += track[lane]
        for code, number, assigned, spare in data["rosters"]:
            if code != train:
                continue
            for model, plain, pickup, length in data["models"]:
                if model == number:
                    for _ in range(spare, assigned):
                        for count in (plain, pickup):
                            for _ in range(count):
                                result += distance
    return result


def verify(data):
    total = direct(data)
    assert type(total) is int and total == log_distance(data)
    return total


def example():
    # Two sessions cover 465 and 1000 mm. Two four-axle carriages
    # and one two-axle carriage take part in each session.
    data = {
        "sessions": ((10, 20, 2, 1), (10, 30, 1, 0)),
        "sections": ((20, 1, 100, 110), (20, 2, 50, 55), (30, 1, 1000, 1010)),
        "rosters": ((10, 31, 3, 1), (10, 32, 2, 1), (9, 31, 1, 0)),
        "models": ((31, 2, 2, 170), (32, 2, 0, 100), (34, 0, 2, 100)),
    }
    assert verify(data) == 14650
    assert verify(dict(data, rosters=data["rosters"] + data["rosters"][:1])) == 26370
    assert verify(dict(data, models=data["models"][2:])) == 0


def main():
    check_source()
    example()
    for seed in (-10**53, -93, -1, 0, 1, 2, 18, 48, 275, 10**75 + 7):
        for n in (1, 2, 3, 4, 5, 6, 7, 8, 16):
            data = generate(seed, n)
            assert data == generate(seed, n)
            shape(data, n, range(n))
            assert verify(data) > 0
            if n == 16:
                for field, table in ((0, "rosters"), (1, "sections")):
                    visits = Counter(row[field] for row in data["sessions"])
                    choices = Counter(row[0] for row in data[table])
                    assert any(visits[k] > 1 and choices[k] > 1 for k in visits)

    shape(generate(38, 8192), 8192, (0, 1, 4095, 8191))


if __name__ == "__main__":
    main()
