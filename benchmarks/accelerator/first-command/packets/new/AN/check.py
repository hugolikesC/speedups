"""Independent checks for the rehearsal planning jobs."""

import ast
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


SOURCES = {"sum": workload.SUM, "ranges": workload.RANGES, "step": "", "walk": ""}


def verify_sources():
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    direct = next(f for f in tree.body if isinstance(f, ast.FunctionDef)
                  and f.name == "direct")
    sums = [ast.dump(call) for call in ast.walk(direct)
            if isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
            and call.func.id == "sum"]
    for source in (workload.SUM, workload.RANGES):
        assert len(source.encode("ascii")) <= 280 and source == source.strip()
        assert len(source.splitlines()) == 1 and ";" not in source
        expr = ast.parse(source).body[0].value
        assert ast.dump(expr) in sums


def vec(items, low, high):
    assert type(items) is tuple and low <= len(items) <= high


def number(value, low=-10_000, high=10_000):
    assert type(value) is int and low <= value <= high


def grouped(data):
    assert type(data) is dict and set(data) == {"props", "cues"}
    for rows in data.values():
        vec(rows, 1, 18)
        for row in rows:
            vec(row, 4, 4)
            for x in row:
                number(x)
    carts = {}
    for cart, copies, strike, place in data["props"]:
        units, labour = carts.get(cart, (0, 0))
        carts[cart] = units + copies, labour + copies * (strike + place)
    total = 0
    for cart, repeats, outward, back in data["cues"]:
        units, labour = carts[cart]
        total += repeats * (labour + units * (outward + back))
    return total


def closed_form(data):
    assert type(data) is dict and set(data) == {"n", "reset", "change"}
    n = data["n"]
    number(n, 0, 18)
    number(data["change"])
    number(data["reset"])
    spans = n * (n + 1) // 2
    steps = n * (n + 1) * (n + 2) // 6
    return spans * data["reset"] + steps * data["change"]


def trace_back(data):
    vec(data, 3, 3)
    state, schedule, ticks = data
    vec(state, 2, 5)
    vec(schedule, 1, 4)
    number(ticks, 0, 120)
    d = len(state)
    for x in state:
        number(x, -4, 12)
    for matrix in schedule:
        vec(matrix, d, d)
        sources = []
        for row in matrix:
            vec(row, d + 1, d + 1)
            for x in row[:-1]:
                number(x, 0, 1)
            assert sum(row[:-1]) == 1
            sources.append(row[:-1].index(1))
            number(row[-1], -4, 4)
        assert sorted(sources) == list(range(d))
    # Follow each final cart to its origin, adding offsets in reverse.
    result = []
    for station in range(d):
        offset = 0
        for t in reversed(range(ticks)):
            row = schedule[t % len(schedule)][station]
            offset += row[-1]
            station = row[:-1].index(1)
        result.append(state[station] + offset)
    assert max(map(abs, result)) <= 12 + 4 * ticks <= 10**12
    return tuple(result)


def cyclic(data):
    vec(data, 3, 3)
    nxt, cost, queries = data
    vec(nxt, 2, 40)
    n = len(nxt)
    vec(cost, n, n)
    vec(queries, 1, 16)
    for target in nxt:
        number(target, 0, n - 1)
    for value in cost:
        number(value)
    results = []
    for query in queries:
        vec(query, 2, 2)
        pos, ticks = query
        number(pos, 0, n - 1)
        number(ticks, 0, 200)
        seen, path, totals = {}, [], [0]
        while pos not in seen:
            seen[pos] = len(path)
            path.append(pos)
            totals.append(totals[-1] + cost[pos])
            pos = nxt[pos]
        extra = 0
        if ticks >= len(path):
            start = seen[pos]
            loops, rest = divmod(ticks - start, len(path) - start)
            ticks = start + rest
            extra = loops * (totals[-1] - totals[start])
        results.append((path[ticks], totals[ticks] + extra))
    return tuple(results)


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for x, y in zip(actual, expected):
            exact(x, y)
    else:
        assert actual == expected


def check(job):
    vec(job, 3, 3)
    kind, source, data = job
    assert type(kind) is str and type(source) is str and source == SOURCES[kind]
    encoded = json.dumps(job, separators=(",", ":"))
    assert len(encoded.encode("ascii")) <= 4096
    oracle = {"sum": grouped, "ranges": closed_form, "step": trace_back, "walk": cyclic}
    expected = oracle[kind](data)
    exact(workload.direct(*job), expected)
    assert json.dumps(job, separators=(",", ":")) == encoded
    return expected


def hand_cases():
    tables = {"props": ((0, 2, 3, 4), (1, 1, 8, 3), (0, 1, 2, 1)),
              "cues": ((0, 2, 5, 1), (1, 1, 2, 2))}
    assert check(("sum", workload.SUM, tables)) == 52 + 18 + 15
    drills = {"n": 3, "change": 20, "reset": 12}
    assert check(("ranges", workload.RANGES, drills)) == 272
    assert check(("ranges", workload.RANGES, dict(drills, n=0))) == 0
    schedule = (((0, 1, 2), (1, 0, -1)), ((1, 0, -1), (0, 1, 3)))
    assert check(("step", "", ((4, -2), schedule, 3))) == (8, -2)
    assert check(("step", "", ((4, -2), schedule, 0))) == (4, -2)
    walk = ((1, 2, 1), (3, -2, 4), ((0, 0), (0, 4), (1, 5), (0, 4)))
    assert check(("walk", "", walk)) == ((0, 0), (2, 3), (2, 2), (2, 3))


def main():
    verify_sources()
    hand_cases()
    checked = 0
    for seed in (0, -13, 91, -(10**75), 10**90 + 7):
        jobs = workload.generate(seed, 128)
        vec(jobs, 128, 128)
        for count in (0, 1, 2, 3, 4, 7, 8, 9, 17, 63, 124, 127, 128):
            short = workload.generate(seed, count)
            vec(short, count, count)
            assert short == jobs[:count]
        for i in range(len(jobs) - 7):
            assert {kind for kind, _, _ in jobs[i:i + 8]} == set(SOURCES)
        for job in jobs:
            check(job)
            checked += 1
    print(checked, "generated jobs and six hand cases passed")


if __name__ == "__main__":
    main()
