"""Validate all job shapes, notation and results independently."""

import ast
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import LEADS, PLOTS, direct, generate


KINDS = {"step", "walk", "sum", "ranges"}


def syntax():
    program = ast.parse(Path(__file__).with_name("workload.py").read_text("ascii"))
    fn = next(item for item in program.body if getattr(item, "name", "") == "direct")
    sums = [ast.dump(node) for node in ast.walk(fn) if type(node) is ast.Call
            and getattr(node.func, "id", "") == "sum"]
    assert len(sums) == 2
    for text in (PLOTS, LEADS):
        assert text.isascii() and text.strip() == text and len(text) <= 280
        assert len(text.splitlines()) == 1 and ";" not in text
        assert ast.dump(ast.parse(text, mode="eval").body) in sums


def vector(v, size):
    assert type(v) is tuple and len(v) == size
    assert all(type(x) is int and abs(x) <= 10000 for x in v)


def check_step(data):
    state, matrices, ticks = data
    d = len(state)
    assert 2 <= d <= 5 and type(ticks) is int and 0 <= ticks <= 120
    vector(state, d)
    assert type(matrices) is tuple and 1 <= len(matrices) <= 4
    for matrix in matrices:
        assert type(matrix) is tuple and len(matrix) == d
        for row in matrix:
            vector(row, d+1)
    for i in range(ticks):
        matrix = matrices[i % len(matrices)]
        state = tuple(row[-1] + sum(a*b for a, b in zip(row, state)) for row in matrix)
        assert all(abs(v) <= 10**12 for v in state)
    return state


def check_walk(data):
    nxt, cost, queries = data
    count = len(nxt)
    assert 2 <= count <= 40
    vector(nxt, count)
    vector(cost, count)
    assert all(0 <= x < count for x in nxt)
    assert type(queries) is tuple and 1 <= len(queries) <= 16
    jumps = [(nxt, cost)]
    for _ in range(7):
        to, price = jumps[-1]
        jumps.append((tuple(to[j] for j in to),
                      tuple(price[i]+price[j] for i, j in enumerate(to))))
    result = []
    for pair in queries:
        vector(pair, 2)
        point, length = pair
        assert 0 <= point < count and 0 <= length <= 200
        total = 0
        for bit, (to, price) in enumerate(jumps):
            if length & (1 << bit):
                total += price[point]
                point = to[point]
        result.append((point, total))
    return tuple(result)


def independent(kind, source, data):
    if kind == "sum":
        assert source == PLOTS and type(data) is dict and set(data) == {"plots", "quotes"}
        for table in data.values():
            assert type(table) is tuple and 1 <= len(table) <= 18
            for row in table:
                vector(row, 4)
        prices = {code: (area, trim, fee) for code, area, trim, fee in data["quotes"]}
        assert len(prices) == len(data["quotes"])
        bill = 0
        for code, width, length, edging in data["plots"]:
            area, trim, fee = prices[code]
            bill += fee + trim*edging + area*(length*width)
        return bill
    if kind == "ranges":
        assert source == LEADS and type(data) is dict
        assert set(data) == {"n", "lead", "depth", "frontage"}
        vector(tuple(data.values()), 4)
        n = data["n"]
        assert 0 <= n <= 18
        points = n*(n+1)//2
        columns = (n-1)*n*(n+1)//6
        return points*data["lead"] + columns*(2*data["depth"] + data["frontage"])
    assert source == "" and type(data) is tuple and len(data) == 3
    return check_step(data) if kind == "step" else check_walk(data)


def equal_types(value, expected):
    assert type(value) is type(expected) and value == expected
    if type(value) is tuple:
        for a, b in zip(value, expected):
            equal_types(a, b)


def hand():
    bill = {"plots": ((0, 2, 3, 8), (1, 4, 5, 7)),
            "quotes": ((0, 200, 30, 500), (1, 120, 50, 200))}
    assert direct("sum", PLOTS, bill) == 1940 + 2950
    leads = {"n": 2, "lead": 12, "depth": 30, "frontage": 20}
    assert direct("ranges", LEADS, leads) == 12 + 42 + 62
    right = ((1,0,1,0,0), (0,1,0,0,30), (0,0,1,0,20), (0,0,1,1,30))
    left = ((1,0,-1,0,0), right[1], right[2], right[3])
    assert direct("step", "", ((0,0,20,0), (right,left), 3)) == (40,90,80,210)
    route = ((1,2,0,2), (10,12,14,15), ((3,3), (1,0), (2,5)))
    assert direct("walk", "", route) == ((1,39), (1,0), (1,60))


def main():
    syntax()
    hand()
    for seed in (0, -7, 1023, 10**35+27):
        jobs = generate(seed, 128)
        assert type(jobs) is tuple and len(jobs) == 128 and jobs == generate(seed, 128)
        for length in (0, 1, 3, 5, 8, 11, 127):
            assert generate(seed, length) == jobs[:length]
        for start in range(len(jobs)-7):
            assert {job[0] for job in jobs[start:start+8]} == KINDS
        for job in jobs:
            assert type(job) is tuple and len(job) == 3
            assert type(job[0]) is str and job[0] in KINDS and type(job[1]) is str
            encoded = json.dumps(job, separators=(",", ":"))
            assert len(encoded.encode("ascii")) <= 4096
            equal_types(direct(*job), independent(*job))
            assert encoded == json.dumps(job, separators=(",", ":"))
    assert generate(1, 8) != generate(2, 8)


if __name__ == "__main__":
    main()
