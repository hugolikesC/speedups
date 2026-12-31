"""Check the written query and count actual pieces on small work orders."""

import ast
from collections import Counter
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


TABLES = ("jobs", "panels", "layers")


def check_source():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    source = next(s for s in module.body if isinstance(s, ast.Assign))
    assert source.targets[0].id == "SOURCE" and source.value.value == SOURCE
    fn = next(s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct")
    assert len(fn.body) == 4
    for name, binding in zip(TABLES, fn.body):
        assert binding.targets[0].id == name
        assert binding.value.value.id == "data" and binding.value.slice.value == name
    query = ast.parse(SOURCE)
    assert len(query.body) == 1 and isinstance(query.body[0], ast.Expr)
    assert isinstance(fn.body[-1], ast.Return)
    assert ast.dump(query.body[0].value) == ast.dump(fn.body[-1].value)


def check_schema(data, n, sample=False):
    assert type(data) is dict and tuple(data) == TABLES
    positions = (0, n // 3, n // 2, n - 1) if sample else range(n)
    for name in TABLES:
        table = data[name]
        assert type(table) is tuple and len(table) == n
        for i in positions:
            row = table[i]
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)


def piece_area(data):
    # Start with a fabric layer. Issue each individual strip and account for
    # the body, heading and lower adjustment as separate rectangles.
    total = 0
    for style, top, bottom, width in data["layers"]:
        for design, construction, height, strips in data["panels"]:
            if construction != style:
                continue
            for chosen, copies, _, _ in data["jobs"]:
                if chosen == design:
                    for _ in range(copies):
                        for _ in range(strips):
                            total += height * width
                            total += top * width
                            total += bottom * width
    return total


def check_small():
    # Six face strips and six lining strips. The unused style and design
    # have no matching order or fabric and must contribute nothing.
    example = {
        "jobs": ((1, 2, 1, 8), (1, 1, 2, 8), (3, 1, 3, 9)),
        "panels": ((1, 9, 3000, 2), (1, 8, 2000, 1), (2, 9, 3500, 2)),
        "layers": ((9, 100, 200, 1500), (9, 50, -50, 1500), (4, 100, 50, 1300)),
    }
    assert direct(example) == piece_area(example) == 56700000
    for seed in (-91, 0, 1, 2, 13, 419, 2**46 + 9):
        for n in (1, 2, 3, 4, 6, 9, 13, 16, 23):
            data = generate(seed, n)
            assert data == generate(seed, n)
            check_schema(data, n)
            jobs = Counter(row[0] for row in data["jobs"])
            panels = Counter(row[0] for row in data["panels"])
            styles = {row[1] for row in data["panels"]}
            layers = Counter(row[0] for row in data["layers"])
            assert jobs.keys() == panels.keys()
            assert styles == layers.keys() and max(layers.values()) <= 3
            assert len({(row[0], row[3]) for row in data["layers"]}) == len(styles)
            assert all(copies > 0 for _, copies, _, _ in data["jobs"])
            assert all(height >= 600 and strips > 0 for _, _, height, strips in data["panels"])
            assert all(600 + top + bottom > 0 and width > 0
                       for _, top, bottom, width in data["layers"])
            if n >= 16:
                assert any(jobs[k] > 1 and panels[k] > 1 for k in jobs)
            got = direct(data)
            assert type(got) is int and got > 0
            assert got == piece_area(data), (seed, n)
    assert generate(1, 16) != generate(2, 16)


if __name__ == "__main__":
    check_source()
    check_small()
    for size in (128, 769, 8192):
        check_schema(generate(271, size), size, sample=True)
    print("Source, small orders and sampled table schemas passed")
