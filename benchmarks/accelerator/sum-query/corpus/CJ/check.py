"""Check the source and both calculations on synthetic metadata only."""

import ast
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, specialist


def syntax():
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    literal, = [s.value for s in tree.body
                if isinstance(s, ast.Assign) and s.targets[0].id == "SOURCE"]
    assert isinstance(literal, ast.Constant) and literal.value == SOURCE
    assert SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    fn, = [s for s in tree.body if isinstance(s, ast.FunctionDef) and s.name == "direct"]
    first, second, result = fn.body
    for binding, name in ((first, "folders"), (second, "counts")):
        assert binding.targets[0].id == name
        assert binding.value.value.id == "data" and binding.value.slice.value == name
    expr = ast.parse(SOURCE, mode="eval").body
    assert isinstance(result, ast.Return) and ast.dump(result.value) == ast.dump(expr)
    assert expr.func.id == "sum" and not expr.keywords
    gen, = expr.args
    assert isinstance(gen, ast.GeneratorExp)
    assert [(g.target.id, g.iter.id) for g in gen.generators] == [
        ("folder", "folders"), ("page", "counts")]
    assert all(not g.ifs and not g.is_async for g in gen.generators)


def compare(folders, counts, known=None):
    data = {"folders": folders, "counts": counts}
    for table in data.values():
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    original = data.copy()
    baseline = direct(data)
    assert data == original and type(baseline) is int
    actual = specialist(data)
    assert data == original and type(actual) is int
    assert actual == baseline, (data, actual, baseline)
    if known is not None:
        assert actual == known, (actual, known)
    return actual


def random_rows(rng, count):
    labels = (-1_000_000, -5, 0, 0, 13, 1_000_000)
    rows = []
    for _ in range(count):
        if rows and rng.randrange(4) == 0:
            rows.append(rng.choice(rows))
        else:
            fields = [rng.choice(labels)]
            for _ in range(3):
                fields.append(rng.choice(labels) if rng.randrange(2)
                              else rng.randint(-1_000_000, 1_000_000))
            rows.append(tuple(fields))
    rng.shuffle(rows)
    return tuple(rows)


def main():
    syntax()
    # Four documents and eight adjacency entries give an 80-byte index.
    # Four per-document transmissions become two directory transmissions.
    folders = ((0, 3, 15, 100), (17, 1, 2, 15))
    counts = ((53, 2, 2, 1), (7, 5, 1, 2), (2, 1, 0, 1), (8, 7, 1, 0))
    compare(folders, counts, 160)
    compare((), counts, 0)
    compare(folders, (), 0)
    compare(((4, 1, 0, 0),) * 3, counts, 0)
    compare(((4, 0, 0, 0),), ((4, 0, 1, 1),) * 2, -40)
    compare(((8, 2, 0, 0),) * 2, ((8, 0, 3, 0),) * 3, 144)
    compare(((1, 3, 0, 0), (1, -1, 0, 0)), counts, 0)

    for seed in range(400):
        rng = Random(seed)
        left = random_rows(rng, rng.randrange(10))
        right = random_rows(rng, rng.randrange(11))
        result = compare(left, right)
        compare(left[::-1], right[::-1], result)
    print("Source, seven hand examples, 400 random pairs and their reversals passed")


if __name__ == "__main__":
    main()
