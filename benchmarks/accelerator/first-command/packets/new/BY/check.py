"""Validate every job against independent arithmetic and hand calculations."""

import ast
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SAMPLES, SWATCHES, direct, generate


SOURCES = {"sum": SAMPLES, "ranges": SWATCHES, "step": "", "walk": ""}


def check_sources():
    module = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    function = next(f for f in module.body
                    if isinstance(f, ast.FunctionDef) and f.name == "direct")
    expressions = {ast.dump(node.value) for node in ast.walk(function)
                   if isinstance(node, ast.Return)}
    for source in (SAMPLES, SWATCHES):
        assert 0 < len(source.encode("ascii")) <= 280
        assert source.isprintable() and source == source.strip() and ";" not in source
        assert ast.dump(ast.parse(source, mode="eval").body) in expressions


def integer(value, lo=-10000, hi=10000):
    assert type(value) is int and lo <= value <= hi


def vector(items, length, lo=-10000, hi=10000):
    assert type(items) is tuple and len(items) == length
    for number in items:
        integer(number, lo, hi)


def quote(data):
    assert type(data) is dict and data.keys() == {"designs", "stock"}
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= 18
        for row in table:
            vector(row, 4)
    amount = 0
    for width, trim, price, handling in data["stock"]:
        matches = [row for row in data["designs"] if row[0] <= width]
        pieces = sum(row[2] for row in matches)
        length = sum(row[1] * row[2] for row in matches)
        amount += price * (length + pieces * trim)
        amount += handling * len(matches) + sum(row[3] for row in matches)
    return amount


def area(data):
    assert type(data) is dict and data.keys() == {"n", "margin", "pitch", "height"}
    for value in data.values():
        integer(value)
    n = data["n"]
    integer(n, 0, 18)
    windows = n * (n + 1) // 2
    repeats = n * (n + 1) * (n + 2) // 6
    return (2 * windows * data["margin"] + repeats * data["pitch"]) * data["height"]


def alignment(data):
    assert type(data) is tuple and len(data) == 3
    state, schedule, ticks = data
    vector(state, 4)
    integer(ticks, 0, 120)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 4
    for matrix in schedule:
        assert type(matrix) is tuple and len(matrix) == 4
        for row in matrix:
            vector(row, 5)
        a, b, c, d = matrix
        assert a[2:4] == b[2:4] == (0, 0)
        assert a[:2] + b[:2] in ((1, 0, 0, 1), (0, -1, 1, 0),
                                  (-1, 0, 0, -1), (0, 1, -1, 0))
        assert c == a[:2] + (1, 0, a[4])
        assert d == b[:2] + (0, 1, b[4])
    x, y, sx, sy = state
    for turn in range(ticks):
        first, second, _, _ = schedule[turn % len(schedule)]
        if first[1] == -1:
            x, y = -y, x
        elif first[1] == 1:
            x, y = y, -x
        elif first[0] == -1:
            x, y = -x, -y
        x += first[-1]
        y += second[-1]
        sx += x
        sy += y
        vector((x, y, sx, sy), 4, -10**12, 10**12)
    return x, y, sx, sy


def cuts(data):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    n = len(nxt)
    assert 2 <= n <= 40
    vector(nxt, n, 0, n - 1)
    vector(cost, n)
    assert type(queries) is tuple and 1 <= len(queries) <= 16
    # Compose complete runs of 1, 2, 4, ..., 128 cuts.
    levels = [tuple(zip(nxt, cost))]
    for _ in range(7):
        half = levels[-1]
        levels.append(tuple((half[j][0], loss + half[j][1]) for j, loss in half))
    answers = []
    for query in queries:
        vector(query, 2)
        index, ticks = query
        integer(index, 0, n - 1)
        integer(ticks, 0, 200)
        waste = 0
        for bit, level in enumerate(levels):
            if ticks & (1 << bit):
                index, loss = level[index]
                waste += loss
        answers.append((index, waste))
    return tuple(answers)


def check_job(job):
    assert type(job) is tuple and len(job) == 3
    kind, source, data = job
    assert type(kind) is str and type(source) is str and source == SOURCES[kind]
    compact = json.dumps(job, separators=(",", ":"))
    assert len(compact.encode("ascii")) <= 4096
    expected = {"sum": quote, "ranges": area, "step": alignment, "walk": cuts}[kind](data)
    actual = direct(*job)
    assert json.dumps(job, separators=(",", ":")) == compact
    assert actual == expected
    if kind in ("sum", "ranges"):
        assert type(actual) is int
    elif kind == "step":
        vector(actual, 4, -10**12, 10**12)
    else:
        assert type(actual) is tuple
        for answer in actual:
            vector(answer, 2, 0, 200 * 10000)
    return actual


def examples():
    designs = ((100, 80, 2, 100),)
    stock = ((99, 1, 4, 50), (100, 5, 3, 70))
    assert check_job(("sum", SAMPLES, {"designs": designs, "stock": stock})) == 680
    sizes = {"n": 2, "margin": 1, "pitch": 8, "height": 12}
    assert check_job(("ranges", SWATCHES, sizes)) == 456
    matrix = ((0, -1, 0, 0, 1), (1, 0, 0, 0, 2),
              (0, -1, 1, 0, 1), (1, 0, 0, 1, 2))
    step = ((2, 3, 0, 0), (matrix,), 2)
    assert check_job(("step", "", step)) == (-3, 0, -5, 4)
    walk = ((1, 4, 4, 4, 5, 6, 7, 0), (0, 2, 1, 0, 0, 0, 0, 0),
            ((0, 2), (2, 1), (1, 0)))
    assert check_job(("walk", "", walk)) == ((4, 2), (4, 1), (1, 0))


def main():
    check_sources()
    examples()
    for seed in (0, -729, 471, 10**42 + 3, -(1 << 130)):
        jobs = generate(seed, 128)
        assert type(jobs) is tuple and len(jobs) == 128
        for count in (0, 1, 3, 4, 7, 8, 9, 25, 63, 127, 128):
            shorter = generate(seed, count)
            assert type(shorter) is tuple and shorter == jobs[:count]
        for start in range(len(jobs) - 7):
            assert {job[0] for job in jobs[start:start + 8]} == SOURCES.keys()
        for job in jobs:
            check_job(job)
    print("Verified 640 generated jobs and four hand calculations.")


if __name__ == "__main__":
    main()
