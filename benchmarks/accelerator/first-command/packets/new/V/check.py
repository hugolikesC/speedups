"""Independent checks for warehouse routing batches."""

import ast
import inspect
import json
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


KINDS = {"sum", "ranges", "step", "walk"}
SOURCES = {
    "sum": ("sum(load[1] * (leg[1] + leg[2] * load[2] + leg[3] * load[3]) "
            "for load in loads for leg in legs if leg[0] == load[0])"),
    "ranges": ("sum(handle + (j - i) * empty + (k - j) * loaded "
               "for k in range(n) for j in range(k) for i in range(j))"),
    "step": "",
    "walk": "",
}


def check_sources():
    tree = ast.parse(inspect.getsource(direct))
    returns = {ast.dump(node.value) for node in ast.walk(tree) if isinstance(node, ast.Return)}
    for source in SOURCES.values():
        if source:
            assert 0 < len(source.encode("ascii")) <= 280
            assert source == source.strip() and "\n" not in source and ";" not in source
            assert ast.dump(ast.parse(source, mode="eval").body) in returns


def integer(x, lo=-10000, hi=10000):
    assert type(x) is int and lo <= x <= hi


def array(a, lo, hi=None):
    assert type(a) is tuple and lo <= len(a) <= (lo if hi is None else hi)


def fields(data, names):
    assert type(data) is dict and data.keys() == set(names)
    assert all(type(name) is str for name in data)


def transfer(data):
    fields(data, ("loads", "legs"))
    for table in data.values():
        array(table, 1, 18)
        for row in table:
            array(row, 4)
            for x in row:
                integer(x)

    # Aggregate trips and tote volumes by route before charging each leg.
    totals = {}
    for route, trips, full, empty in data["loads"]:
        a, b, c = totals.get(route, (0, 0, 0))
        totals[route] = a + trips, b + full * trips, c + empty * trips
    assert totals.keys() <= {row[0] for row in data["legs"]}
    value = 0
    for route, base, full_rate, empty_rate in data["legs"]:
        trips, full, empty = totals.get(route, (0, 0, 0))
        value += base * trips + full_rate * full + empty_rate * empty
    return value


def aisle(data):
    fields(data, ("n", "empty", "loaded", "handle"))
    for value in data.values():
        integer(value)
    n = data["n"]
    integer(n, 0, 18)
    # Each of the two gaps has the same sum over all triples by reflection.
    return comb(n, 3) * data["handle"] + comb(n + 1, 4) * (data["empty"] + data["loaded"])


def patrol(data):
    array(data, 3)
    state, schedule, ticks = data
    array(state, 5)
    for x in state:
        integer(x)
    array(schedule, 1, 4)
    integer(ticks, 0, 120)
    headings = ((1, 0), (0, 1), (-1, 0), (0, -1))
    x, y, u, v, distance = state
    facing = headings.index((u, v))
    route = []
    for matrix in schedule:
        array(matrix, 5)
        for row in matrix:
            array(row, 6)
            for a in row:
                integer(a)
        length = matrix[4][5]
        integer(length, 10, 100)
        c, s = matrix[2][2], matrix[3][2]
        assert matrix == (
            (1, 0, length, 0, 0, 0),
            (0, 1, 0, length, 0, 0),
            (0, 0, c, -s, 0, 0),
            (0, 0, s, c, 0, 0),
            (0, 0, 0, 0, 1, length),
        )
        route.append((length, headings.index((c, s))))
    assert sum(turn for _, turn in route) % 4
    # Track a compass direction and odometer without matrix multiplication.
    for tick in range(ticks):
        length, turn = route[tick % len(route)]
        dx, dy = headings[facing]
        x += dx * length
        y += dy * length
        distance += length
        facing = (facing + turn) % 4
        assert max(abs(x), abs(y), abs(distance)) <= 10**12
    return x, y, *headings[facing], distance


def conveyor(data):
    array(data, 3)
    nxt, cost, queries = data
    array(nxt, 2, 40)
    array(cost, len(nxt))
    for pos in nxt:
        integer(pos, 0, len(nxt) - 1)
    for charge in cost:
        integer(charge)
    array(queries, 1, 16)
    answers = []
    for query in queries:
        array(query, 2)
        start, ticks = query
        integer(start, 0, len(nxt) - 1)
        integer(ticks, 0, 200)
        # Find the first repeated station, then split into full laps and a tail.
        path = []
        pos = start
        while pos not in path:
            path.append(pos)
            pos = nxt[pos]
        root = path.index(pos)
        laps, stop = 0, ticks
        if ticks >= root:
            laps, rest = divmod(ticks - root, len(path) - root)
            stop = root + rest
        total = sum(cost[i] for i in path[:stop]) + laps * sum(cost[i] for i in path[root:])
        answers.append((path[stop], total))
    return tuple(answers)


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert type(actual) is int and actual == expected


def check_job(job):
    array(job, 3)
    kind, source, data = job
    assert type(kind) is str and kind in KINDS
    assert type(source) is str and source == SOURCES[kind]
    encoded = json.dumps(job, separators=(",", ":"))
    assert len(encoded.encode("ascii")) <= 4096
    expected = {"sum": transfer, "ranges": aisle, "step": patrol, "walk": conveyor}[kind](data)
    same(direct(*job), expected)
    assert json.dumps(job, separators=(",", ":")) == encoded


def hand_cases():
    rows = {"loads": ((1, 2, 3, 1),), "legs": ((1, 7, 5, 2), (2, 8, 3, 1))}
    same(direct("sum", SOURCES["sum"], rows), 48)
    bays = {"n": 4, "empty": 2, "loaded": 3, "handle": 5}
    same(direct("ranges", SOURCES["ranges"], bays), 45)
    left = ((1, 0, 10, 0, 0, 0), (0, 1, 0, 10, 0, 0), (0, 0, 0, -1, 0, 0),
            (0, 0, 1, 0, 0, 0), (0, 0, 0, 0, 1, 10))
    state = (1, -2, 1, 0, 6)
    same(direct("step", "", (state, (left,), 0)), state)
    same(direct("step", "", (state, (left,), 3)), (1, 8, 0, -1, 36))
    belt = ((1, 0, 1), (5, 7, 2), ((2, 3), (1, 0), (0, 200)))
    same(direct("walk", "", belt), ((1, 14), (1, 0), (0, 1200)))


def main():
    check_sources()
    hand_cases()
    for seed in (0, 1, -7, 219, (1 << 5000) + 91, -(1 << 1024) - 13):
        jobs = generate(seed, 128)
        array(jobs, 128)
        assert jobs == generate(seed, 128)
        counts = range(129) if seed == 0 else (0, 1, 3, 4, 7, 8, 15, 27, 64, 127)
        for count in counts:
            part = generate(seed, count)
            array(part, count)
            assert part == jobs[:count]
        for i in range(len(jobs) - 7):
            assert {kind for kind, _, _ in jobs[i:i + 8]} == KINDS
        for job in jobs:
            check_job(job)


if __name__ == "__main__":
    main()
