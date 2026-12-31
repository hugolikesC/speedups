"""Validate job shapes, literal expressions and independent answers."""

import ast
from inspect import getsource
from json import dumps
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from workload import BANDS, TRAYS, direct, generate


def check_sources():
    body = ast.parse(getsource(direct))
    sums = [ast.dump(v) for v in ast.walk(body) if isinstance(v, ast.Call)
            and isinstance(v.func, ast.Name) and v.func.id == "sum"]
    assert len(sums) == 2
    for source in (BANDS, TRAYS):
        assert source.isascii() and source.strip() == source and len(source) <= 280
        assert len(source.splitlines()) == 1 and ";" not in source
        assert ast.dump(ast.parse(source).body[0].value) in sums


def check_fields(value):
    if type(value) is int:
        assert -10000 <= value <= 10000
    elif type(value) is tuple:
        for child in value:
            check_fields(child)
    else:
        assert type(value) is dict and all(type(key) is str for key in value)
        for child in value.values():
            check_fields(child)


def advance(data):
    state, schedule, ticks = data
    d = len(state)
    assert 3 <= d <= 5 and 1 <= len(schedule) <= 4 and 0 <= ticks <= 120
    for matrix in schedule:
        assert len(matrix) == d and all(len(row) == d + 1 for row in matrix)
    rates = [matrix[1][-1] for matrix in schedule]
    assert all(0 <= rate <= 51 for rate in rates)
    assert state[0] >= max(rates)*ticks and min(state) >= 0 and sum(state) <= 10000
    # Each arrival moves one place per tick. The newest d-2 arrivals
    # remain on the belt and every older one has already left.
    incoming = [rates[t % len(rates)] for t in range(ticks)]
    queue = list(reversed(state[1:-1])) + incoming
    size = d - 2
    return (state[0] - sum(incoming), *reversed(queue[-size:]), state[-1] + sum(queue[:-size]))


def walk(data):
    nxt, cost, queries = data
    n = len(nxt)
    assert 2 <= n <= 40 and len(cost) == n and all(0 <= v < n for v in nxt)
    assert 1 <= len(queries) <= 16
    assert all(0 <= v < n and 0 <= k <= 200 for v, k in queries)
    # Double both the successor distance and the consumed length.
    states = [v for v, _ in queries]
    totals = [0] * len(queries)
    bit = 1
    while bit <= 200:
        for i, (_, ticks) in enumerate(queries):
            if ticks & bit:
                totals[i] += cost[states[i]]
                states[i] = nxt[states[i]]
        cost = tuple(c + cost[v] for c, v in zip(cost, nxt))
        nxt = tuple(nxt[v] for v in nxt)
        bit *= 2
    return tuple(zip(states, totals))


def verify(job):
    assert type(job) is tuple and len(job) == 3
    kind, source, data = job
    assert type(kind) is type(source) is str
    assert len(dumps(job, separators=(",", ":")).encode("ascii")) <= 4096
    check_fields(data)
    if kind == "sum":
        assert source == BANDS and data.keys() == {"orders", "bands"}
        for table in data.values():
            assert type(table) is tuple and 1 <= len(table) <= 18
            assert all(type(row) is tuple and len(row) == 4 for row in table)
        quantities = {}
        for code, cases, packs, spare in data["orders"]:
            quantities[code] = quantities.get(code, 0) + cases*packs + spare
        expected = sum(quantities.get(code, 0)*(w+w+d+d+seam)
                       for code, w, d, seam in data["bands"])
    elif kind == "ranges":
        assert source == TRAYS and data.keys() == {"n", "pitch", "seam", "copies"}
        n = data["n"]
        assert 0 <= n <= 18
        # Reflecting each tray through the size range makes the
        # average sum of side counts exactly n + 1.
        layouts = n * (n+1) // 2
        expected = layouts * data["copies"] * (2*data["pitch"]*(n+1) + data["seam"])
    elif kind == "step":
        assert not source and type(data) is tuple and len(data) == 3
        expected = advance(data)
    else:
        assert kind == "walk" and not source and type(data) is tuple and len(data) == 3
        expected = walk(data)
    actual = direct(*job)
    assert type(actual) is type(expected) and actual == expected
    if kind == "step":
        assert all(type(x) is int for x in actual) and sum(actual) == sum(data[0])
    if kind == "walk":
        assert all(type(pair) is tuple and all(type(x) is int for x in pair) for pair in actual)


def main():
    check_sources()
    # Thirteen bands at 210 mm plus four at 280 mm.
    example = {"orders": ((8, 2, 6, 1), (9, 1, 4, 0)), "bands": ((9, 90, 40, 20), (8, 70, 30, 10))}
    assert direct("sum", BANDS, example) == 3850
    assert direct("ranges", TRAYS, dict(n=2, pitch=100, seam=10, copies=2)) == 3660
    matrix = ((1, 0, 0, 0, -3), (0, 0, 0, 0, 3), (0, 1, 0, 0, 0), (0, 0, 1, 1, 0))
    assert direct("step", "", ((20, 2, 4, 8), (matrix,), 2)) == (14, 3, 3, 14)
    path = ((1, 2, 1), (30, 210, 280), ((0, 4), (2, 0), (1, 3)))
    assert direct("walk", "", path) == ((2, 730), (2, 0), (2, 700))

    for seed in (0, -723, 2**113 + 71):
        jobs = generate(seed, 128)
        assert type(jobs) is tuple and len(jobs) == 128
        for count in (0, 1, 3, 4, 5, 7, 8, 17, 67, 127, 128):
            assert generate(seed, count) == jobs[:count]
        for start in range(len(jobs) - 7):
            assert {j[0] for j in jobs[start:start+8]} == {"sum", "ranges", "step", "walk"}
        for job in jobs:
            verify(job)
        assert jobs == generate(seed, 128)
    print("All checks passed.")


if __name__ == "__main__":
    main()
