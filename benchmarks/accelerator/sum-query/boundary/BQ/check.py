"""Check the static query and reconstruct small test schedules independently."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def check_formula():
    assert SOURCE.isascii() and "\n" not in SOURCE and len(SOURCE) <= 800
    expression, = ast.parse(SOURCE).body
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    routine, = (node for node in tree.body
                if isinstance(node, ast.FunctionDef) and node.name == "direct")
    assert isinstance(routine.body[-1], ast.Return)
    assert ast.dump(expression.value) == ast.dump(routine.body[-1].value)


def schedule(data):
    elapsed = 0
    for capacity, startup, per_clip, per_second in data["pedals"]:
        for collection, tracks, clips, seconds in data["banks"]:
            if tracks > capacity:
                continue
            for family, repeats, audition, reset in data["jobs"]:
                if family != collection:
                    continue
                for _ in range(repeats):
                    elapsed += startup
                    elapsed += clips * per_clip
                    elapsed += seconds * per_second
                    elapsed += audition
                    elapsed += reset
    return elapsed


def schema(data, n):
    assert type(data) is dict and set(data) == {"jobs", "banks", "pedals"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 10**6 for x in row)


def check():
    check_formula()
    for seed in (-31, 0, 1, 2, 19, 117, 2049, 10**12 + 7):
        for n in (1, 2, 3, 5, 8, 9, 13, 16):
            data = generate(seed, n)
            schema(data, n)
            assert data == generate(seed, n)
            result = direct(data)
            assert type(result) is int and result > 0
            assert result == schedule(data), (seed, n)

    # Two identical units meet the track limit exactly. A smaller unit,
    # a larger arrangement and the unrelated collections contribute nothing.
    data = {
        "jobs": ((10, 2, 1000, 100), (10, 1, 1500, 100), (12, 1, 1000, 100)),
        "banks": ((10, 3, 6, 24), (10, 4, 4, 20), (11, 1, 2, 14)),
        "pedals": ((3, 100, 5, 2), (2, 90, 6, 3), (3, 100, 5, 2)),
    }
    assert direct(data) == schedule(data) == 8668
    data["pedals"] = ((2, 90, 6, 3),) * 3
    assert direct(data) == schedule(data) == 0
    schema(generate(721, 8192), 8192)


if __name__ == "__main__":
    check()
    print("Passed formula, schedule, determinism and schema checks")
