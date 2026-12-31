"""Validate the mixed request stream and independently recompute each reply."""

import ast
import inspect
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import PACKING, TRAVEL, direct, generate


SOURCES = {"sum": PACKING, "ranges": TRAVEL, "step": "", "walk": ""}


def check_sources():
    tree = ast.parse(inspect.getsource(direct))
    returned = {ast.dump(node.value) for node in ast.walk(tree) if isinstance(node, ast.Return)}
    for source in (PACKING, TRAVEL):
        assert 0 < len(source.encode("ascii")) <= 280 and source.strip() == source
        assert source.isprintable() and ";" not in source
        assert ast.dump(ast.parse(source).body[0].value) in returned


def vector(values, low, high):
    assert type(values) is tuple and low <= len(values) <= high
    assert all(type(x) is int and -10000 <= x <= 10000 for x in values)


def padding(data):
    assert type(data) is dict and set(data) == {"lots", "pads"}
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= 18
        for row in table:
            vector(row, 4, 4)
    # Pool the lengths, widths and case counts before applying each plan.
    pooled = {}
    for code, qty, length, width in data["lots"]:
        totals = pooled.setdefault(code, [0, 0, 0])
        totals[0] += qty * length
        totals[1] += qty * width
        totals[2] += qty
    answer = 0
    for code, long, short, spare in data["pads"]:
        total_length, total_width, qty = pooled[code]
        answer += long * total_length + short * total_width + spare * qty
    return answer


def distance(data):
    assert type(data) is dict and set(data) == {"n", "dock", "rowgap", "baygap"}
    vector(tuple(data.values()), 4, 4)
    n = data["n"]
    assert 0 <= n <= 18
    sites = n * (n + 1) // 2
    bay_total = (n - 1) * n * (n + 1) // 6
    return 2 * (sites * data["dock"] + (2 * data["rowgap"] + data["baygap"]) * bay_total)


def queues(data):
    assert type(data) is tuple and len(data) == 3
    state, schedule, ticks = data
    vector(state, 2, 5)
    d = len(state)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 4
    assert type(ticks) is int and 0 <= ticks <= 120
    for matrix in schedule:
        assert type(matrix) is tuple and len(matrix) == d
        for row in matrix:
            vector(row, d + 1, d + 1)
        for j in range(d):
            occupied = [i for i, row in enumerate(matrix) if row[j]]
            assert len(occupied) == 1 and matrix[occupied[0]][j] == 1
            assert occupied[0] in ((j, j + 1) if 0 < j < d - 1 else (j,))
        assert matrix[1][-1] == -matrix[0][-1] >= 0
        assert all(row[-1] == 0 for row in matrix[2:])

    # Move downstream queues first, so a case cannot advance twice.
    waiting = list(state)
    for t in range(ticks):
        phase = schedule[t % len(schedule)]
        for j in range(d - 2, 0, -1):
            if phase[j + 1][j]:
                waiting[j + 1] += waiting[j]
                waiting[j] = 0
        batch = phase[1][-1]
        waiting[0] -= batch
        waiting[1] += batch
        assert sum(waiting) == sum(state) and 0 <= min(waiting) <= max(waiting) <= 10**12
    return tuple(waiting)


def routes(data):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    vector(nxt, 2, 40)
    vector(cost, len(nxt), len(nxt))
    assert all(0 <= j < len(nxt) for j in nxt)
    assert type(queries) is tuple and 1 <= len(queries) <= 16
    # Compose jumps of 1, 2, 4, ... 128 handoffs independently.
    jumps = [tuple(zip(nxt, cost))]
    for _ in range(7):
        old = jumps[-1]
        jumps.append(tuple((old[j][0], seconds + old[j][1]) for j, seconds in old))
    answers = []
    for query in queries:
        vector(query, 2, 2)
        pos, count = query
        assert 0 <= pos < len(nxt) and 0 <= count <= 200
        total = 0
        for bit, jump in enumerate(jumps):
            if count & (1 << bit):
                pos, amount = jump[pos]
                total += amount
        answers.append((pos, total))
    return tuple(answers)


def check_job(job):
    assert type(job) is tuple and len(job) == 3
    kind, source, data = job
    assert type(kind) is str and type(source) is str and source == SOURCES[kind]
    raw = json.dumps(job, separators=(",", ":"))
    assert len(raw.encode("ascii")) <= 4096
    expected = {"sum": padding, "ranges": distance, "step": queues, "walk": routes}[kind](data)
    got = direct(*job)
    assert json.dumps(job, separators=(",", ":")) == raw
    assert type(got) is type(expected) and got == expected
    if kind == "step":
        assert all(type(v) is int for v in got)
    if kind == "walk":
        assert all(type(pair) is tuple and all(type(x) is int for x in pair) for pair in got)


def hand_cases():
    packing = {
        "lots": ((0, 2, 80, 30), (1, 1, 60, 26)),
        "pads": ((0, 2, 1, 5), (1, 1, 2, 4), (0, 1, 1, 9)),
    }
    plan = {"n": 2, "dock": 300, "rowgap": 110, "baygap": 80}
    hold = ((1, 0, 0, -1), (0, 1, 0, 1), (0, 0, 1, 0))
    send = ((1, 0, 0, -1), (0, 0, 0, 1), (0, 1, 1, 0))
    walk = ((1, 2, 0, 1), (20, 10, 19, 8), ((0, 3), (3, 2), (1, 0), (3, 5), (0, 3)))
    for kind, data, expected in (
        ("sum", packing, 2 * (195 + 119) + 116),
        ("ranges", plan, 2 * (300 + 410 + 490)),
        ("step", ((3, 0, 0), (hold, send), 2), (1, 1, 1)),
        ("walk", walk, ((0, 49), (2, 18), (1, 0), (2, 67), (0, 49))),
    ):
        job = kind, SOURCES[kind], data
        check_job(job)
        assert direct(*job) == expected


def main():
    check_sources()
    hand_cases()
    orders = set()
    for seed in (0, 1, -13, 2**90 + 71):
        batch = generate(seed, 128)
        assert type(batch) is tuple and len(batch) == 128
        assert batch == generate(seed, 128)
        for count in (0, 1, 2, 3, 4, 7, 8, 9, 63, 127):
            assert generate(seed, count) == batch[:count]
        for i in range(121):
            assert {job[0] for job in batch[i:i+8]} == set(SOURCES)
        for job in batch:
            check_job(job)
        for i in range(0, 128, 4):
            venue = {kind: data for kind, _, data in batch[i:i+4]}
            orders.add(tuple(venue))
            n = venue["ranges"]["n"]
            cases = sum(lot[1] for lot in venue["sum"]["lots"])
            assert cases == n * (n + 1) // 2 == sum(venue["step"][0])
            assert venue["walk"][2][0] == (0, n + 1)
    assert len(orders) >= 4


if __name__ == "__main__":
    main()
