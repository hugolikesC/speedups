"""Cross-check the four staffing reports and their shared plan sizes."""

import ast
import inspect
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SHOWS, TOURS, direct, generate


def inputs(obj):
    if type(obj) is int:
        assert -10000 <= obj <= 10000
    elif type(obj) is dict:
        for key, value in obj.items():
            assert type(key) is str
            inputs(value)
    else:
        assert type(obj) is tuple
        for value in obj:
            inputs(value)


def check_source():
    function = ast.parse(inspect.getsource(direct)).body[0]
    for kind, text in (("sum", SHOWS), ("ranges", TOURS)):
        assert text.isascii() and len(text) <= 280
        assert text == text.strip() and text.splitlines() == [text]
        branch = next(s for s in function.body if isinstance(s, ast.If)
                      and s.test.comparators[0].value == kind)
        assert ast.dump(ast.parse(text).body[0].value) == ast.dump(branch.body[-1].value)


def show_cost(data):
    assert type(data) is dict and data.keys() == {"shows", "roles"}
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= 18
        assert all(type(row) is tuple and len(row) == 4 for row in table)
    heads, extra = {}, {}
    for code, people, setup, handover in data["roles"]:
        heads[code] = heads.get(code, 0) + people
        extra[code] = extra.get(code, 0) + people * (setup + handover)
    total = 0
    for code, repeats, minutes, reset in data["shows"]:
        total += repeats * ((minutes + reset) * heads[code] + extra[code])
    return total


def tour_cost(data):
    assert type(data) is dict and data.keys() == {"n", "prep", "briefing", "transfer"}
    n = data["n"]
    assert 0 <= n <= 18
    total = 0
    for length in range(1, n + 1):
        minutes = data["prep"] + length * data["briefing"] + (length - 1) * data["transfer"]
        total += (n + 1 - length) * minutes
    return total


def rotation(data):
    state, phases, ticks = data
    d = len(state)
    assert 2 <= d <= 5 and 1 <= len(phases) <= 4 and 0 <= ticks <= 120
    for matrix in phases:
        assert len(matrix) == d and all(len(row) == d + 1 for row in matrix)
        assert matrix[-1][-2] == 1
        origin = matrix[0].index(1)
        for i, row in enumerate(matrix[:-1]):
            assert row.count(0) == d and row.index(1) == (origin + i) % (d - 1)
    teams, balance = state[:-1], state[-1]
    for tick in range(ticks):
        matrix = phases[tick % len(phases)]
        balance += matrix[-1][-1]
        for post, people in enumerate(teams):
            balance += matrix[-1][post] * people
        k = matrix[0].index(1)
        teams = teams[k:] + teams[:k]
        assert abs(balance) <= 10**12
    return teams + (balance,)


def relief(data):
    nxt, cost, queries = data
    n = len(nxt)
    assert 2 <= n <= 40 and len(cost) == n and 1 <= len(queries) <= 16
    assert all(0 <= dest < n for dest in nxt)
    assert all(0 <= start < n and 0 <= steps <= 200 for start, steps in queries)
    powers = [tuple(zip(nxt, cost))]
    for _ in range(7):
        prev = powers[-1]
        powers.append(tuple((prev[j][0], price + prev[j][1]) for j, price in prev))
    result = []
    for station, ticks in queries:
        minutes = 0
        for bit, table in enumerate(powers):
            if ticks & (1 << bit):
                station, delta = table[station]
                minutes += delta
        result.append((station, minutes))
    return tuple(result)


def verify(job):
    assert type(job) is tuple and len(job) == 3
    kind, source, data = job
    assert type(kind) is type(source) is str
    assert len(json.dumps(job, separators=(",", ":")).encode("ascii")) <= 4096
    inputs(data)
    assert source == {"sum": SHOWS, "ranges": TOURS, "step": "", "walk": ""}[kind]
    answer = direct(*job)
    reference = {"sum": show_cost, "ranges": tour_cost, "step": rotation, "walk": relief}
    expected = reference[kind](data)
    assert type(answer) is type(expected) and answer == expected
    if kind == "walk":
        assert all(type(row) is tuple and all(type(a) is int for a in row) for row in answer)
    if kind == "step":
        assert all(type(a) is int for a in answer)


def check():
    check_source()
    assert direct("sum", SHOWS, {"shows": ((1, 2, 12, 3),),
                                 "roles": ((1, 2, 5, 1), (2, 1, 0, 0))}) == 84
    assert direct("ranges", TOURS, {"n": 2, "prep": 2, "briefing": 4, "transfer": 1}) == 23
    swap = ((0, 1, 0, 0), (1, 0, 0, 0), (5, 2, 1, -15))
    assert direct("step", "", ((2, 3, -1), (swap,), 2)) == (2, 3, 4)
    route = ((1, 2, 1), (5, 2, 4), ((0, 3), (2, 0), (0, 3)))
    assert direct("walk", "", route) == ((1, 11), (2, 0), (1, 11))

    for seed in (-2**93 - 3, -1, 0, 1, 2, 2**143 + 27):
        jobs = generate(seed, 128)
        assert type(jobs) is tuple and len(jobs) == 128
        assert jobs == generate(seed, 128)
        for count in (0, 1, 3, 4, 7, 8, 9, 21, 87, 127):
            assert generate(seed, count) == jobs[:count]
        for i in range(121):
            assert {j[0] for j in jobs[i:i+8]} == {"sum", "ranges", "step", "walk"}
        for i, job in enumerate(jobs):
            assert job not in jobs[:i]
            verify(job)
        for i in range(0, 128, 4):
            plan = {kind: data for kind, _, data in jobs[i:i+4]}
            n = plan["ranges"]["n"]
            assert n == len(plan["sum"]["shows"]) == len(set(plan["walk"][0]))
            teams = plan["step"][0][:-1]
            assert n == sum(teams) - len(teams)


if __name__ == "__main__":
    check()
