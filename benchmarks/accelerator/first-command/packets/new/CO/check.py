"""Check the public job schema and compare against independent calculations."""

import ast
import inspect
import json
import os
import sys
from math import comb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import direct, generate


def vector(values, width):
    assert type(values) is tuple and len(values) == width
    assert all(type(x) is int and -10000 <= x <= 10000 for x in values)


def rebates_by_crate(data):
    assert type(data) is dict and set(data) == {"orders", "rebates"}
    for rows in data.values():
        assert type(rows) is tuple and 1 <= len(rows) <= 18
        for row in rows:
            vector(row, 4)
    total = 0
    for order in data["orders"]:
        for crate in range(1, order[0] + 1):
            for tier in data["rebates"]:
                if crate >= tier[0]:
                    for size in (1, 2, 3):
                        total += order[size] * tier[size]
    return total


def grade_frequencies(data):
    assert type(data) is dict and set(data) == {"n", "wrap", "stems", "base", "gap"}
    vector(tuple(data.values()), 5)
    n = data["n"]
    assert 0 <= n <= 18
    if n < 3:
        return 0
    # Each grade appears with every pair of the other grades.
    prices = n * data["base"] + data["gap"] * n * (n - 1) // 2
    return comb(n, 3) * data["wrap"] + comb(n - 1, 2) * prices * data["stems"]


def bucket_ledger(data):
    assert type(data) is tuple and len(data) == 3
    state, schedule, ticks = data
    vector(state, 5)
    assert type(ticks) is int and 0 <= ticks <= 120
    assert type(schedule) is tuple and 1 <= len(schedule) <= 4
    for matrix in schedule:
        assert type(matrix) is tuple and len(matrix) == 5
        for row in matrix:
            vector(row, 6)
        assert matrix[0][-1] == -matrix[1][-1]
    ready, rented, returning, washing, cash = state
    inventory = sum(state[:4])
    for i in range(ticks):
        matrix = schedule[i % len(schedule)]
        sent = matrix[1][-1]
        cash += rented * matrix[4][1] + washing * matrix[4][3] + matrix[4][-1]
        ready += washing - sent
        washing, returning, rented = returning, rented, sent
        assert min(ready, rented, returning, washing) >= 0
        assert ready + rented + returning + washing == inventory <= 10**12
        assert abs(cash) <= 10**12
    return ready, rented, returning, washing, cash


def doubled_routes(data):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    n = len(nxt)
    assert 2 <= n <= 40
    vector(nxt, n)
    vector(cost, n)
    assert all(0 <= stop < n for stop in nxt)
    assert type(queries) is tuple and 1 <= len(queries) <= 16
    jumps = [tuple(zip(nxt, cost))]
    for _ in range(7):
        old = jumps[-1]
        jumps.append(tuple((old[v][0], c + old[v][1]) for v, c in old))
    result = []
    for query in queries:
        vector(query, 2)
        stop, ticks = query
        assert 0 <= stop < n and 0 <= ticks <= 200
        total = 0
        for bit, pairs in enumerate(jumps):
            if ticks & (1 << bit):
                stop, delta = pairs[stop]
                total += delta
        result.append((stop, total))
    return tuple(result)


def same(actual, expected):
    assert type(actual) is type(expected) and actual == expected
    if type(expected) is tuple:
        for a, b in zip(actual, expected):
            same(a, b)


def verify_source(kind, source, expressions):
    if kind in ("step", "walk"):
        assert source == ""
        return
    assert 0 < len(source.encode("ascii")) <= 280 and source == source.strip()
    assert all(32 <= ord(ch) <= 126 and ch != ";" for ch in source)
    tree = ast.parse(source, mode="eval").body
    assert ast.dump(tree) in expressions
    assert type(tree) is ast.Call and tree.func.id == "sum"
    (terms,) = tree.args
    assert type(terms) is ast.GeneratorExp
    loops = terms.generators
    if kind == "sum":
        assert [loop.iter.id for loop in loops] == ["orders", "rebates"]
        assert [len(loop.ifs) for loop in loops] == [0, 1]
    else:
        assert [loop.iter.func.id for loop in loops] == ["range"] * 3
        assert [loop.iter.args[0].id for loop in loops] == ["n", "high", "mid"]
        assert not any(loop.ifs for loop in loops)


def check():
    checks = {"sum": rebates_by_crate, "ranges": grade_frequencies,
              "step": bucket_ledger, "walk": doubled_routes}
    expressions = {ast.dump(node) for node in ast.walk(ast.parse(inspect.getsource(direct)))
                   if type(node) is ast.Call}
    sources = {}
    checked = 0
    for seed in (0, 31, -17, 2**129 + 5, -(2**257 + 77)):
        jobs = generate(seed, 128)
        assert type(jobs) is tuple and len(jobs) == 128
        counts = range(129) if seed == 0 else (0, 1, 3, 4, 7, 8, 17, 127, 128)
        for count in counts:
            assert generate(seed, count) == jobs[:count]
        for start in range(len(jobs) - 7):
            assert {job[0] for job in jobs[start:start + 8]} == set(checks)
        for job in jobs:
            assert type(job) is tuple and len(job) == 3
            kind, source, data = job
            assert type(kind) is str and kind in checks and type(source) is str
            assert len(json.dumps(job, separators=(",", ":")).encode("ascii")) <= 4096
            if kind not in sources:
                verify_source(kind, source, expressions)
                sources[kind] = source
            assert source == sources[kind]
            expected = checks[kind](data)
            same(direct(*job), expected)
            checked += 1

    # Crates 2 through 4 each earn four cents, plus seven more on crate 4.
    sample = {"orders": ((4, 2, 1, 0),), "rebates": ((2, 1, 2, 3), (4, 2, 3, 4))}
    same(direct("sum", sources["sum"], sample), 19)
    single = {"n": 3, "wrap": 10, "stems": 2, "base": 20, "gap": 5}
    same(direct("ranges", sources["ranges"], single), 160)
    shift = ((1, 0, 0, 1, 0, -6), (0, 0, 0, 0, 0, 6), (0, 1, 0, 0, 0, 0),
             (0, 0, 1, 0, 0, 0), (0, 12, 0, -3, 1, -30))
    rental = ((60, 4, 3, 2, 100), (shift,), 2)
    # The two shifts earn 12 and 33 cents after expenses.
    same(direct("step", "", rental), (53, 6, 6, 4, 145))
    route = ((1, 3, 0, 2), (3, -2, 4, 0), ((0, 4), (1, 0), (2, 2), (0, 4)))
    same(direct("walk", "", route), ((0, 5), (1, 0), (1, 7), (0, 5)))
    assert checked >= 100
    print("Verified", checked, "generated jobs and hand examples")


if __name__ == "__main__":
    check()
