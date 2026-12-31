"""Independent arithmetic and physical checks on the mixed plan."""

import ast
import json
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def vector(row, width):
    assert type(row) is tuple and len(row) == width
    assert all(type(x) is int and -10000 <= x <= 10000 for x in row)


def check_snow(data):
    assert type(data) is dict and data.keys() == {"trails", "storms"}
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= 18
        for row in table:
            vector(row, 4)
    # Increasing storm depths allow each trail to enter the active area once.
    trails = sorted(data["trails"])
    cursor = area = litres = 0
    for depth, later, settled, thaw in sorted(data["storms"]):
        while cursor < len(trails) and trails[cursor][0] <= depth:
            _, length, width, excluded = trails[cursor]
            area += length * width - excluded
            cursor += 1
        litres += area * (depth + later - settled - thaw)
    return litres


def check_wedge(data):
    assert type(data) is dict and data.keys() == {"n", "setup", "haul", "side", "climb"}
    vector(tuple(data.values()), 5)
    n = data["n"]
    assert 0 <= n <= 18
    # The four gaps from zero through lift, band and row to n-1 are
    # symmetric. Row sums three gaps, band sums two and lift sums one.
    pushes = comb(n + 2, 3)
    one_gap = comb(n + 2, 4)
    return pushes * data["setup"] + one_gap * (3 * data["haul"] + 2 * data["side"] + data["climb"])


def check_lanes(data):
    assert type(data) is tuple and len(data) == 3
    state, schedule, ticks = data
    d = len(state)
    assert 3 <= d <= 5
    vector(state, d)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 4
    assert type(ticks) is int and 0 <= ticks <= 120
    length = schedule[0][0][1]
    assert state[1] in (-1, 1) and state[0] == (length if state[1] < 0 else 0)
    rounds, tail = divmod(ticks, len(schedule))
    width = fuel = 0
    for k, matrix in enumerate(schedule):
        assert type(matrix) is tuple and len(matrix) == d
        for row in matrix:
            vector(row, d + 1)
        visits = rounds + int(k < tail)
        width += visits * matrix[2][-1]
        if d == 5:
            fuel += visits * matrix[4][-1]
    # The direction-dependent fuel premiums cancel in consecutive pairs.
    final = -state[1] if ticks % 2 else state[1]
    report = [length if final < 0 else 0, final, state[2] + width]
    if d >= 4:
        report.append(state[3] + length * width)
    if d == 5:
        report.append(state[4] + fuel + (ticks % 2) * state[1] * length)
    assert all(abs(v) <= 10**12 for v in report)
    return tuple(report)


def check_circuits(data):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    n = len(nxt)
    assert 2 <= n <= 40
    vector(nxt, n)
    vector(cost, n)
    assert sorted(nxt) == list(range(n))
    assert type(queries) is tuple and 1 <= len(queries) <= 16
    result = []
    for pair in queries:
        vector(pair, 2)
        start, steps = pair
        assert 0 <= start < n and 0 <= steps <= 200
        lap = [start]
        while nxt[lap[-1]] != start:
            lap.append(nxt[lap[-1]])
            assert len(lap) <= n
        full, remainder = divmod(steps, len(lap))
        elapsed = full * sum(cost[i] for i in lap) + sum(cost[i] for i in lap[:remainder])
        result.append((lap[remainder], elapsed))
    return tuple(result)


def hand_examples():
    snow = {"trails": ((30, 100, 5, 20), (50, 150, 4, 0)),
            "storms": ((30, 3, 2, 1), (20, 10, 1, 1))}
    wedge = {"n": 2, "setup": 20, "haul": 3, "side": 2, "climb": 1}
    matrix = ((1, 100, 0, 0, 0, 0), (0, -1, 0, 0, 0, 0),
              (0, 0, 1, 0, 0, 3), (0, 0, 0, 1, 0, 300),
              (0, 100, 0, 0, 1, 500))
    lanes = ((0, 1, 2, 0, 0), (matrix,), 3)
    walk = ((1, 0), (110, 140), ((1, 3), (0, 0)))
    assert workload.direct("sum", workload.SNOW, snow) == 14400
    assert workload.direct("ranges", workload.WEDGE, wedge) == 94
    assert workload.direct("step", "", lanes) == (100, -1, 11, 900, 1600)
    assert workload.direct("walk", "", walk) == ((0, 390), (0, 0))


def exact(got, want):
    assert type(got) is type(want) and got == want
    if type(want) is tuple:
        for a, b in zip(got, want):
            exact(a, b)


def check():
    hand_examples()
    controls = {"sum": check_snow, "ranges": check_wedge,
                "step": check_lanes, "walk": check_circuits}
    sources = {"sum": workload.SNOW, "ranges": workload.WEDGE, "step": "", "walk": ""}
    code = ast.parse(Path(workload.__file__).read_text(encoding="ascii"))
    direct, = (node for node in code.body if isinstance(node, ast.FunctionDef)
               and node.name == "direct")
    returned = {ast.dump(node.value) for node in ast.walk(direct) if isinstance(node, ast.Return)}
    for text in (workload.SNOW, workload.WEDGE):
        assert text.isascii() and text.strip() == text and len(text) <= 280
        assert "\n" not in text and ";" not in text
        assert ast.dump(ast.parse(text, mode="eval").body) in returned

    for seed in (-111, 0, 75, 10**85 + 99):
        jobs = workload.generate(seed, 128)
        assert type(jobs) is tuple and len(jobs) == 128
        assert jobs == workload.generate(seed, 128)
        for count in (0, 1, 4, 5, 6, 7, 8, 9, 31, 127):
            assert workload.generate(seed, count) == jobs[:count]
        for start in range(len(jobs) - 7):
            assert {kind for kind, _, _ in jobs[start:start+8]} == controls.keys()
        for job in jobs:
            assert type(job) is tuple and len(job) == 3
            kind, source, data = job
            assert type(kind) is type(source) is str and source == sources[kind]
            original = json.dumps(job, separators=(",", ":"))
            assert len(original.encode("ascii")) <= 4096
            expected = controls[kind](data)
            exact(workload.direct(*job), expected)
            assert json.dumps(job, separators=(",", ":")) == original
    print("Checks passed")


if __name__ == "__main__":
    check()
