"""Check the mixed report against independent controls for each operation."""

import ast
import builtins
import inspect
import json
import keyword
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import RANGE_SOURCE, SUM_SOURCE, direct, generate


def check_sources():
    written = ast.parse(inspect.getsource(direct))
    sums = {ast.dump(node) for node in ast.walk(written)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "sum"}
    assert len(sums) == 2
    for source in (SUM_SOURCE, RANGE_SOURCE):
        assert source.isascii() and source.isprintable() and len(source) <= 280
        assert source == source.strip() and ";" not in source
        tree = ast.parse(source).body[0].value
        assert ast.dump(tree) in sums
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and node.id not in ("sum", "range"):
                assert node.id[0].isalpha() and node.id not in vars(builtins)
                assert not keyword.iskeyword(node.id)
            if isinstance(node, ast.Subscript):
                assert 0 <= node.slice.value <= 3
        gen = tree.args[0]
        assert len(gen.generators) == 2 and not gen.generators[0].ifs
        assert len(gen.generators[1].ifs) == int(source == SUM_SOURCE)


def check_data(value):
    if type(value) is int:
        assert abs(value) <= 10000
    elif type(value) is tuple:
        for item in value:
            check_data(item)
    else:
        assert type(value) is dict and all(type(key) is str for key in value)
        for item in value.values():
            check_data(item)


def reference(kind, source, data):
    if kind == "sum":
        assert source == SUM_SOURCE and type(data) is dict and data.keys() == {"orders", "books"}
        for rows in data.values():
            assert type(rows) is tuple and 1 <= len(rows) <= 18
            assert all(type(row) is tuple and len(row) == 4 and all(type(v) is int for v in row)
                       for row in rows)
        costs = {code: (printing + royalty, packing)
                 for code, printing, royalty, packing in data["books"]}
        assert len(costs) == len(data["books"])
        revenue = expenses = 0
        for code, count, price, postage in data["orders"]:
            unit, parcel = costs[code]
            revenue += count * price
            expenses += count * unit + parcel + postage
        return revenue - expenses
    if kind == "ranges":
        assert source == RANGE_SOURCE and type(data) is dict
        assert data.keys() == {"n", "initial", "growth", "sales", "storage"}
        assert all(type(v) is int for v in data.values()) and 0 <= data["n"] <= 18
        exposure = 0
        for title in range(data["n"]):
            months = data["n"] - title
            start = data["initial"] + title * data["growth"]
            assert start >= (months - 1) * data["sales"]
            exposure += months * start - data["sales"] * (months * (months-1) // 2)
        return exposure * data["storage"]
    assert source == "" and type(data) is tuple and len(data) == 3
    if kind == "step":
        state, schedule, ticks = data
        assert type(state) is type(schedule) is tuple and type(ticks) is int
        assert len(state) == 4 and all(type(x) is int for x in state)
        assert 1 <= len(schedule) <= 4 and 0 <= ticks <= 120
        for matrix in schedule:
            assert type(matrix) is tuple and len(matrix) == len(state)
            for row in matrix:
                assert type(row) is tuple and len(row) == len(state)+1
                assert all(type(x) is int for x in row)
        for i in range(ticks):
            state = tuple(sum(a*b for a, b in zip(row, state + (1,)))
                          for row in schedule[i % len(schedule)])
            assert max(map(abs, state)) <= 10**12
        return state
    assert kind == "walk"
    nxt, cost, queries = data
    assert all(type(part) is tuple for part in data)
    assert 2 <= len(nxt) == len(cost) <= 40 and 1 <= len(queries) <= 16
    assert all(type(x) is int and 0 <= x < len(nxt) for x in nxt)
    assert all(type(v) is int for v in cost)
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2 and all(type(v) is int for v in pair)
        assert 0 <= pair[0] < len(nxt) and 0 <= pair[1] <= 200
    block = tuple(zip(nxt, cost))
    answers = [(x, 0) for x, _ in queries]
    for power in range(8):
        for i, (_, steps) in enumerate(queries):
            if steps & (1 << power):
                x, total = answers[i]
                y, change = block[x]
                answers[i] = (y, total + change)
        block = tuple((block[y][0], change + block[y][1]) for y, change in block)
    return tuple(answers)


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for x, y in zip(actual, expected):
            same(x, y)
    else:
        assert actual == expected


def main():
    check_sources()
    # Margins after both per-copy charges and both parcel charges are
    # 3*720 - 180 = 1980 cents and 2*800 - 120 = 1480 cents.
    hand = {"books": ((9, 300, 100, 20), (7, 200, 80, 30)),
            "orders": ((7, 3, 1000, 150), (9, 2, 1200, 100))}
    assert direct("sum", SUM_SOURCE, hand) == 3460
    assert direct("ranges", RANGE_SOURCE,
                  dict(n=3, initial=100, growth=20, sales=5, storage=2)) == 1320
    # Cash after the first delivery is -400. Collecting its 2600 invoice
    # in week two and paying 240 for packing leaves 1960.
    weeks = (
        ((1, -1, 0, 0, 8), (0, 1, 0, 0, 2), (0, 650, 0, 0, 0), (0, -25, 1, 1, -1600)),
        ((1, -1, 0, 0, 0), (0, 1, 0, 0, -2), (0, 650, 0, 0, 0), (0, -40, 1, 1, 0)),
    )
    assert direct("step", "", ((50, 4, 300, 1000), weeks, 2)) == (48, 4, 3900, 1960)
    press = ((1, 2, 3, 1), (7, -3, 2, 4), ((0, 4), (3, 0), (1, 2), (0, 4)))
    assert direct("walk", "", press) == ((1, 10), (3, 0), (3, -1), (1, 10))
    required = {"sum", "ranges", "step", "walk"}
    checked = 0
    for seed in (-10**50, -1, 0, 9, 274, 10**30 + 1):
        jobs = generate(seed, 128)
        assert type(jobs) is tuple and len(jobs) == 128
        for count in (0, 1, 3, 4, 7, 8, 9, 39, 127, 128):
            assert generate(seed, count) == jobs[:count]
        for i in range(len(jobs)-7):
            assert {job[0] for job in jobs[i:i+8]} == required
        for job in jobs:
            assert type(job) is tuple and len(job) == 3
            assert type(job[0]) is type(job[1]) is str
            assert len(json.dumps(job, separators=(",", ":")).encode("ascii")) <= 4096
            check_data(job[2])
            same(direct(*job), reference(*job))
            checked += 1
        assert jobs == generate(seed, 128)
    print(checked, "jobs, source identity, mixed order and hand calculations verified")


if __name__ == "__main__":
    main()
