"""Independent small checks for equipment desk jobs."""

import ast
from collections import deque
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def vector(values, size, lo=-10000, hi=10000):
    assert type(values) is tuple and len(values) == size
    assert all(type(v) is int and lo <= v <= hi for v in values)


def quote_total(data):
    assert type(data) is dict and data.keys() == {"rigs", "heads"}
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= 18
        for row in table:
            vector(row, 4, 1)
    # Add newly eligible supports in decreasing order of rated payload.
    heads = sorted(data["heads"], reverse=True)
    index = quantity = charges = total = 0
    for mass, rate, prep, units in sorted(data["rigs"], reverse=True):
        while index < len(heads) and heads[index][0] >= mass:
            _, price, fee, stock = heads[index]
            quantity += stock
            charges += (price + fee) * stock
            index += 1
        total += units * (charges + quantity * (rate + prep))
    return total


def storage(data):
    assert type(data) is dict and data.keys() == {"n", "lead", "burst", "frame_mb"}
    vector(tuple(data.values()), 4, 0)
    n = data["n"]
    assert 0 <= n <= 18
    windows = n * (n + 1) // 2
    lengths = n * (n + 1) * (n + 2) // 6
    return (data["lead"] * windows + data["burst"] * lengths) * data["frame_mb"]


def carousel(data):
    assert type(data) is tuple and len(data) == 3
    state, schedule, ticks = data
    d = len(state)
    assert 2 <= d <= 5 and type(ticks) is int and 0 <= ticks <= 120
    vector(state, d, 0)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 4
    moves = []
    for matrix in schedule:
        assert type(matrix) is tuple and len(matrix) == d
        for row in matrix:
            vector(row, d + 1, 0)
        destination, = (j for j, row in enumerate(matrix) if row[-1])
        assert destination in (0, d - 1)
        turn = int(destination != 0)
        for j, row in enumerate(matrix):
            assert sum(row[:-1]) == 1 and row[(j + turn) % d] == 1
        moves.append((turn, matrix[destination][-1]))

    # Write to the physical front card, then rotate slots.
    cards = deque(state)
    for i in range(ticks):
        turn, added = moves[i % len(moves)]
        cards[0] += added
        cards.rotate(-turn)
        assert all(0 <= size <= 10**12 for size in cards)
    return tuple(cards)


def routes(data):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    n = len(nxt)
    assert 2 <= n <= 40
    vector(nxt, n, 0, n - 1)
    vector(cost, n)
    assert type(queries) is tuple and 1 <= len(queries) <= 16
    out = []
    for query in queries:
        vector(query, 2, 0, 200)
        start, ticks = query
        assert start < n
        path, prefix, seen = [], [0], [-1] * n
        here = start
        while seen[here] < 0:
            seen[here] = len(path)
            path.append(here)
            prefix.append(prefix[-1] + cost[here])
            here = nxt[here]
        first = seen[here]
        if ticks < first:
            out.append((path[ticks], prefix[ticks]))
        else:
            rounds, tail = divmod(ticks - first, len(path) - first)
            total = rounds * (prefix[-1] - prefix[first]) + prefix[first + tail]
            out.append((path[first + tail], total))
    return tuple(out)


def check_job(job):
    assert type(job) is tuple and len(job) == 3
    kind, source, data = job
    assert type(kind) is str and type(source) is str
    assert source.isascii() and source == source.strip() and len(source) <= 280
    assert len(json.dumps(job, separators=(",", ":")).encode("ascii")) <= 4096
    if kind == "sum":
        assert source == workload.SUM_SOURCE
        expected = quote_total(data)
    elif kind == "ranges":
        assert source == workload.RANGES_SOURCE
        expected = storage(data)
    elif kind == "step":
        assert source == ""
        expected = carousel(data)
    else:
        assert kind == "walk" and source == ""
        expected = routes(data)
    got = workload.direct(*job)
    assert got == expected and type(got) is type(expected)
    if kind == "step":
        vector(got, len(data[0]), -10**12, 10**12)
    if kind == "walk":
        for pair in got:
            vector(pair, 2, -2000000, 2000000)


def check_sources():
    module = ast.parse(Path(workload.__file__).read_text(encoding="ascii"))
    fn = next(node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == "direct")
    literals = {ast.dump(node.value) for node in ast.walk(fn) if isinstance(node, ast.Return)
                and isinstance(node.value, ast.Call) and node.value.func.id == "sum"}
    assert literals == {ast.dump(ast.parse(src, mode="eval").body)
                        for src in (workload.SUM_SOURCE, workload.RANGES_SOURCE)}


def hand_cases():
    # Only the lighter rig fits either support. Six pairs at 3950 cents
    # and two at 4100 cents produce an aggregate of 31900 cents.
    quotes = {"rigs": ((2000, 3000, 100, 2), (3000, 3500, 200, 1)),
              "heads": ((2000, 800, 50, 3), (2500, 900, 100, 1))}
    bracket = {"n": 2, "lead": 1, "burst": 3, "frame_mb": 20}
    schedule = (((0, 1, 0), (1, 0, 60)), ((0, 1, 0), (1, 0, 80)))
    walk = ((2, 0, 1), (30, -10, 15), ((0, 0), (0, 1), (1, 3), (2, 4)))
    for job, answer in (
        (("sum", workload.SUM_SOURCE, quotes), 31900),
        (("ranges", workload.RANGES_SOURCE, bracket), 300),
        (("ranges", workload.RANGES_SOURCE, dict(bracket, n=0)), 0),
        (("step", "", ((100, 200), schedule, 0)), (100, 200)),
        (("step", "", ((100, 200), schedule, 3)), (280, 220)),
        (("walk", "", walk), ((0, 0), (2, 30), (1, 35), (1, 50))),
    ):
        check_job(job)
        assert workload.direct(*job) == answer


def main():
    check_sources()
    hand_cases()
    kinds = {"sum", "ranges", "step", "walk"}
    for seed in (0, -7, 94, 2**137 + 3, -(2**180 + 11)):
        jobs = workload.generate(seed, 128)
        assert type(jobs) is tuple and len(jobs) == 128
        for start in range(121):
            assert {job[0] for job in jobs[start:start + 8]} == kinds
        for job in jobs:
            check_job(job)
        assert jobs == workload.generate(seed, 128)
        counts = range(129) if seed == 0 else (0, 1, 3, 4, 7, 8, 9, 63, 127)
        for count in counts:
            batch = workload.generate(seed, count)
            assert type(batch) is tuple and len(batch) == count and batch == jobs[:count]
    print("OK")


if __name__ == "__main__":
    main()
