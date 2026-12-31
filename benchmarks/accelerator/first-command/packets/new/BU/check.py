"""Validate dispatch jobs independently of the literal reference loops."""

import ast
from collections import deque
import inspect
import json
from math import comb
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from workload import RANGES_SOURCE, SUM_SOURCE, direct, generate


def sources():
    tree = ast.parse(inspect.getsource(direct))
    returns = [node.value for node in ast.walk(tree) if isinstance(node, ast.Return)]
    for text in (SUM_SOURCE, RANGES_SOURCE):
        assert text.isascii() and text.isprintable() and len(text) <= 280
        assert text == text.strip() and ";" not in text
        literal = ast.dump(ast.parse(text, mode="eval").body)
        assert sum(ast.dump(node) == literal for node in returns) == 1


def vector(values, size):
    assert type(values) is tuple and len(values) == size
    assert all(type(v) is int and abs(v) <= 10000 for v in values)


def invoice(data):
    assert type(data) is dict and set(data) == {"duties", "rates"}
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= 18
        for row in table:
            vector(row, 4)
    # Invoice circuit count, total distance and total minutes by tariff.
    usage = {code: [0, 0, 0] for code, _, _, _ in data["rates"]}
    assert len(usage) == len(data["rates"])
    for code, count, km, minutes in data["duties"]:
        subtotal = usage[code]
        subtotal[0] += count
        subtotal[1] += km * count
        subtotal[2] += minutes * count
    total = 0
    for code, fixed, distance, driver in data["rates"]:
        runs, km, minutes = usage[code]
        total += runs * fixed + km * distance + minutes * driver
    return total


def rides(data):
    assert type(data) is dict and set(data) == {"n", "leg", "dwell"}
    vector(tuple(data.values()), 3)
    n = data["n"]
    assert 0 <= n <= 18
    # A dwell occurs once per increasing triple of stops. Distances
    # count the same triples plus one leg for each origin and destination.
    return data["leg"] * comb(n + 1, 3) + data["dwell"] * comb(n, 3)


def rotate(data):
    assert type(data) is tuple and len(data) == 3
    state, schedule, ticks = data
    d = len(state)
    vector(state, d)
    assert 2 <= d <= 5 and type(schedule) is tuple and 1 <= len(schedule) <= 4
    assert type(ticks) is int and 0 <= ticks <= 120
    for matrix in schedule:
        assert type(matrix) is tuple and len(matrix) == d
        for i, row in enumerate(matrix):
            vector(row, d + 1)
            if i < d - 2:
                assert row == tuple(int(j == i + 1) for j in range(d + 1))
            elif i == d - 2:
                assert row[:-1] == tuple(int(j == 0) for j in range(d))
            else:
                assert row == tuple(int(j in (0, d - 1)) for j in range(d + 1))
    queue = deque(state[:-1])
    total = state[-1]
    for i in range(ticks):
        departure = queue.popleft()
        total += departure
        queue.append(departure + schedule[i % len(schedule)][-2][-1])
        assert abs(total) <= 10**12 and all(abs(x) <= 10**12 for x in queue)
    return tuple(queue) + (total,)


def jumps(data):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    size = len(nxt)
    vector(nxt, size)
    vector(cost, size)
    assert 2 <= size <= 40 and all(0 <= x < size for x in nxt)
    assert type(queries) is tuple and 1 <= len(queries) <= 16
    # Compose powers of two independently of route numbering.
    powers = [(nxt, cost)]
    for _ in range(7):
        ends, changes = powers[-1]
        powers.append((tuple(ends[x] for x in ends),
                       tuple(changes[i] + changes[x] for i, x in enumerate(ends))))
    answers = []
    for request in queries:
        vector(request, 2)
        stop, ticks = request
        assert 0 <= stop < size and 0 <= ticks <= 200
        change = 0
        for bit, (ends, changes) in enumerate(powers):
            if ticks & (1 << bit):
                change += changes[stop]
                stop = ends[stop]
        answers.append((stop, change))
    return tuple(answers)


def check_job(job):
    assert type(job) is tuple and len(job) == 3
    kind, source, data = job
    assert type(kind) is type(source) is str
    assert source == {"sum": SUM_SOURCE, "ranges": RANGES_SOURCE, "step": "", "walk": ""}[kind]
    encoded = json.dumps(job, separators=(",", ":"))
    assert len(encoded.encode("ascii")) <= 4096
    expected = {"sum": invoice, "ranges": rides, "step": rotate, "walk": jumps}[kind](data)
    result = direct(*job)
    assert json.dumps(job, separators=(",", ":")) == encoded
    assert result == expected
    if kind in ("sum", "ranges"):
        assert type(result) is int
    elif kind == "step":
        assert type(result) is tuple and all(type(x) is int for x in result)
    else:
        assert type(result) is tuple
        for pair in result:
            assert type(pair) is tuple and len(pair) == 2 and all(type(x) is int for x in pair)


def check_board(batch):
    data = {kind: payload for kind, _, payload in batch}
    assert len(data) == 4
    corridor = data["ranges"]
    stops = corridor["n"]
    length = 2 * (stops - 1)
    nxt, cost, _ = data["walk"]
    assert nxt.index(0) + 1 == length
    _, schedule, ticks = data["step"]
    assert all(abs(step[-2][-1] - sum(cost[:length])) <= 45 for step in schedule)
    _, trips, _, minutes = data["sum"]["duties"][0]
    one_way = (stops - 1) * corridor["leg"] + (stops - 2) * corridor["dwell"]
    assert 0 <= ticks <= trips
    assert 2 * (one_way + 120) <= minutes * 60 <= 2 * (one_way + 300) + 59


def by_hand():
    ledger = {"duties": ((2, 2, 6, 30), (1, 1, 4, 20)),
              "rates": ((1, 500, 50, 40), (2, 600, 60, 45))}
    assert direct("sum", SUM_SOURCE, ledger) == 2 * 2310 + 1500
    assert direct("ranges", RANGES_SOURCE, {"n": 4, "leg": 120, "dwell": 20}) == 1280
    moves = (((0, 1, 0, 0), (1, 0, 0, -7), (1, 0, 1, 0)),
             ((0, 1, 0, 0), (1, 0, 0, 2), (1, 0, 1, 0)))
    assert direct("step", "", ((15, -5, 0), moves, 3)) == (-3, 1, 18)
    trace = ((1, 2, 3, 0, 2), (5, -3, 4, -2, 7), ((4, 2), (1, 0), (3, 5), (4, 2)))
    assert direct("walk", "", trace) == ((3, 11), (1, 0), (0, 2), (3, 11))


def check():
    sources()
    by_hand()
    for seed in (-115, 0, 1, 902, 10**40 + 11):
        jobs = generate(seed, 128)
        assert type(jobs) is tuple and len(jobs) == 128 and jobs == generate(seed, 128)
        for count in (0, 1, 2, 3, 4, 5, 7, 8, 9, 31, 67, 100, 127):
            assert generate(seed, count) == jobs[:count]
        for i in range(len(jobs) - 7):
            assert {job[0] for job in jobs[i:i + 8]} == {"sum", "ranges", "step", "walk"}
        for job in jobs:
            check_job(job)
        for i in range(0, len(jobs), 4):
            check_board(jobs[i:i + 4])
    assert generate(0, 8) != generate(1, 8)
    print("All checks passed")


if __name__ == "__main__":
    check()
