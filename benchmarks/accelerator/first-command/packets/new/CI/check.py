"""Schema and independent arithmetic checks for display planning."""

import ast
import builtins
import json
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def check_sources():
    module = ast.parse(Path(workload.__file__).read_text(encoding="ascii"))
    direct, = (node for node in module.body if isinstance(node, ast.FunctionDef)
               and node.name == "direct")
    returns = {ast.dump(node.value) for node in ast.walk(direct) if isinstance(node, ast.Return)}
    for source in (workload.SPACE, workload.READINGS):
        assert len(source.encode("ascii")) <= 280 and source.strip() == source
        assert len(source.splitlines()) == 1 and ";" not in source
        expression = ast.parse(source, mode="eval").body
        assert ast.dump(expression) in returns
        for node in ast.walk(expression):
            if isinstance(node, ast.Name) and node.id not in ("sum", "range"):
                assert node.id[0].isalpha() and not keyword.iskeyword(node.id)
                assert not hasattr(builtins, node.id)


def fields(data):
    if type(data) is tuple:
        for value in data:
            fields(value)
    else:
        assert type(data) is int and -10000 <= data <= 10000


def spare_space(data):
    assert type(data) is dict and set(data) == {"mounts", "bays"}
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= 18
        for row in table:
            assert type(row) is tuple and len(row) == 4
            fields(row)
    # Sweep by height, accumulating the combined footprint of eligible mounts.
    mounts = sorted(data["mounts"])
    i = copies = footprint = result = 0
    for height, qty, width, fittings in sorted(data["bays"]):
        while i < len(mounts) and mounts[i][0] <= height:
            _, stock, base, clearance = mounts[i]
            copies += stock
            footprint += stock * (base + clearance)
            i += 1
        result += qty * ((width - fittings) * copies - footprint)
    return result


def comparison_time(data):
    assert type(data) is dict and set(data) == {"n", "settle", "pace"}
    for value in data.values():
        fields(value)
    n = data["n"]
    assert 0 <= n <= 18
    pairs = n * (n - 1) // 2
    one_way = (n - 1) * n * (n + 1) // 6
    return pairs * data["settle"] + 2 * one_way * data["pace"]


def exposure(data):
    fields(data)
    state, program, ticks = data
    assert type(state) is tuple and 2 <= len(state) <= 5
    assert type(program) is tuple and 1 <= len(program) <= 4 and 0 <= ticks <= 120
    for phase in program:
        assert type(phase) is tuple and len(phase) == len(state)
        assert all(type(row) is tuple and len(row) == len(state) + 1 for row in phase)
        assert phase[0][:-1] == (1,) + (0,) * (len(state) - 1)
        assert phase[0][-1] in (-1, 0)
        for j, row in enumerate(phase[1:]):
            assert row[1:-1] == tuple(int(i == j) for i in range(len(state) - 1))
            assert 0 <= row[0] <= 10 and 0 <= row[-1] <= 40
    # Lamp levels at one phase form an arithmetic progression over cycles.
    cycles, tail = divmod(ticks, len(program))
    drift = sum(phase[0][-1] for phase in program)
    start = state[0]
    totals = list(state)
    for i, phase in enumerate(program):
        count = cycles + int(i < tail)
        levels = count * start + drift * count * (count - 1) // 2
        for j, row in enumerate(phase[1:], 1):
            totals[j] += row[0] * levels + count * row[-1]
        start += phase[0][-1]
        totals[0] += count * phase[0][-1]
    assert 0 < totals[0] <= state[0] and max(totals) <= 10**12
    return tuple(totals)


def routes(data):
    fields(data)
    nxt, costs, queries = data
    assert all(type(v) is tuple for v in data)
    assert 2 <= len(nxt) == len(costs) <= 40 and sorted(nxt) == list(range(len(nxt)))
    assert 1 <= len(queries) <= 16
    # Square the movement and cost tables to form jumps of 1, 2, 4, ... stops.
    jumps = [tuple(zip(nxt, costs))]
    for _ in range(7):
        previous = jumps[-1]
        jumps.append(tuple((previous[dest][0], charge + previous[dest][1])
                           for dest, charge in previous))
    answers = []
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, ticks = query
        assert 0 <= start < len(nxt) and 0 <= ticks <= 200
        total = 0
        for bit, jump in enumerate(jumps):
            if ticks & (1 << bit):
                start, extra = jump[start]
                total += extra
        answers.append((start, total))
    return tuple(answers)


def same(got, want):
    assert type(got) is type(want) and got == want
    if type(want) is tuple:
        for value, expected in zip(got, want):
            same(value, expected)


def main():
    check_sources()
    references = {"sum": (workload.SPACE, spare_space),
                  "ranges": (workload.READINGS, comparison_time),
                  "step": ("", exposure), "walk": ("", routes)}
    for seed in (0, 37, -(10**42), 2**100 + 5):
        jobs = workload.generate(seed, 128)
        assert type(jobs) is tuple and len(jobs) == 128
        for size in (0, 1, 4, 5, 7, 8, 29, 64, 126, 127, 128):
            assert workload.generate(seed, size) == jobs[:size]
        for i in range(len(jobs) - 7):
            assert {job[0] for job in jobs[i:i + 8]} == set(references)
        for job in jobs:
            assert type(job) is tuple and len(job) == 3
            kind, source, data = job
            assert type(kind) is str and type(source) is str
            template, oracle = references[kind]
            assert source == template
            if not template:
                assert type(data) is tuple and len(data) == 3
            wire = json.dumps(job, separators=(",", ":"))
            assert len(wire.encode("ascii")) <= 4096
            expected = oracle(data)
            same(workload.direct(*job), expected)
            assert json.dumps(job, separators=(",", ":")) == wire

    stock = {"mounts": ((500, 2, 300, 50), (700, 1, 200, 40)),
             "bays": ((500, 2, 800, 60), (650, 1, 600, 60))}
    same(workload.direct("sum", workload.SPACE, stock), 4 * 390 + 2 * 190)
    same(workload.direct("ranges", workload.READINGS, dict(n=3, settle=60, pace=4)), 212)
    same(workload.direct("step", "", ((200, 10), (((1, 0, -1), (2, 1, 5)),), 2)), (198, 818))
    same(workload.direct("walk", "", ((1, 2, 0), (30, 40, 50), ((0, 4), (1, 0), (2, 2)))),
         ((1, 150), (1, 0), (1, 80)))
    print("All display planning checks passed.")


if __name__ == "__main__":
    main()
