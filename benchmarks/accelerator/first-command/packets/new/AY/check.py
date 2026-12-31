"""Check the four job formats and compare direct replies with independent rules."""

import ast
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def ints(row, length):
    assert type(row) is tuple and len(row) == length
    assert all(type(v) is int and -10000 <= v <= 10000 for v in row)


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(b) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def price(data):
    assert type(data) is dict and data.keys() == {"orders", "supplies"}
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= 18
        for row in table:
            ints(row, 4)
    # Price each repair class for each model before processing orders.
    rates = {}
    for model, full, quick, cents in data["supplies"]:
        totals = rates.setdefault(model, [0, 0, 0])
        totals[0] += full * cents
        totals[1] += quick * cents
        totals[2] += cents
    total = 0
    for model, full, quick, spare in data["orders"]:
        major, minor, extra = rates[model]
        total += major * full + minor * quick + extra * spare
    return total


def inspections(data):
    assert type(data) is dict and data.keys() == {"n", "initial", "minutes", "wear"}
    ints(tuple(data.values()), 4)
    n = data["n"]
    assert 0 <= n <= 18
    # Each cohort sees a consecutive sequence of ages starting with zero.
    total = 0
    for j in range(n):
        visits = n - j
        ages = visits * (visits - 1) // 2
        total += (data["initial"] + j) * (visits * data["minutes"] + ages * data["wear"])
    return total


def workshop(data):
    assert type(data) is tuple and len(data) == 3
    state, schedule, ticks = data
    d = len(state)
    ints(state, d)
    assert 2 <= d <= 5 and type(ticks) is int and 0 <= ticks <= 120
    assert type(schedule) is tuple and 1 <= len(schedule) <= 4
    for day in schedule:
        assert type(day) is tuple and len(day) == d
        for row in day:
            ints(row, d + 1)
    # Track outstanding batches in a queue and recover the available stock.
    total = sum(state[:-1])
    waiting = list(state[1:-1])
    bill = state[-1]
    for day_index in range(ticks):
        day = schedule[day_index % len(schedule)]
        finished = waiting.pop()
        waiting.insert(0, day[1][-1])
        bill += finished * day[-1][-3] + day[-1][-1]
        assert 0 <= total - sum(waiting) <= total and 0 <= bill <= 10**12
    return (total - sum(waiting), *waiting, bill)


def rounds(data):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    n = len(nxt)
    ints(nxt, n)
    ints(cost, n)
    assert 2 <= n <= 40 and all(0 <= x < n for x in nxt)
    assert type(queries) is tuple and 1 <= len(queries) <= 16
    # Each new jump represents two copies of the preceding jump.
    powers = [tuple(zip(nxt, cost))]
    for _ in range(7):
        old = powers[-1]
        powers.append(tuple((old[y][0], w + old[y][1]) for y, w in old))
    results = []
    for request in queries:
        ints(request, 2)
        x, steps = request
        assert 0 <= x < n and 0 <= steps <= 200
        total = 0
        for k, jump in enumerate(powers):
            if steps & (1 << k):
                x, amount = jump[x]
                total += amount
        results.append((x, total))
    return tuple(results)


def check_expressions(sources):
    # Compare syntax trees only. The supplied strings are never executed.
    tree = ast.parse(Path(__file__).with_name("workload.py").read_text())
    fn = next(v for v in tree.body if isinstance(v, ast.FunctionDef) and v.name == "direct")
    expressions = [ast.dump(v.value) for v in ast.walk(fn)
                   if isinstance(v, ast.Return) and isinstance(v.value, ast.Call)]
    for kind in ("sum", "ranges"):
        assert ast.dump(ast.parse(sources[kind]).body[0].value) in expressions


def worked(sources):
    parts = {"orders": ((1, 2, 3, 1),),
             "supplies": ((1, 4, 1, 30), (1, 2, 0, 100), (2, 4, 1, 500))}
    # Twelve pieces at 30 cents and five at 100 cents.
    assert direct("sum", sources["sum"], parts) == 860
    weeks = {"n": 3, "initial": 2, "minutes": 5, "wear": 1}
    assert direct("ranges", sources["ranges"], weeks) == 36 + 33 + 20
    matrices = (((1, 1, 0, -3), (0, 0, 0, 3), (0, 250, 1, 100)),
                ((1, 1, 0, -5), (0, 0, 0, 5), (0, 300, 1, 150)))
    for ticks, expected in ((0, (60, 4, 0)), (3, (61, 3, 3500))):
        assert direct("step", "", ((60, 4, 0), matrices, ticks)) == expected
    route = ((2, 2, 3, 1), (4, 5, 6, 7), ((0, 4), (1, 3), (0, 0), (0, 4)))
    assert direct("walk", "", route) == ((2, 22), (1, 18), (0, 0), (2, 22))


if __name__ == "__main__":
    controls = {"sum": price, "ranges": inspections, "step": workshop, "walk": rounds}
    sources = {}
    checked = 0
    for seed, count in ((0, 128), (1, 81), (-37, 57), (2**90 + 67, 33), (-2**120, 16)):
        jobs = generate(seed, count)
        assert type(jobs) is tuple and len(jobs) == count
        assert jobs == generate(seed, count)
        for subcount in (0, 1, 2, 3, 4, 7, 8, 9, count-1):
            assert generate(seed, subcount) == jobs[:subcount]
        for i in range(count - 7):
            assert {job[0] for job in jobs[i:i+8]} == controls.keys()
        for job in jobs:
            assert type(job) is tuple and len(job) == 3
            kind, source, data = job
            assert type(kind) is str and kind in controls and type(source) is str
            assert source.isascii() and source.isprintable() and source == source.strip()
            assert len(source) <= 280 and ";" not in source
            assert (source == "") == (kind in ("walk", "step"))
            assert sources.setdefault(kind, source) == source
            assert len(json.dumps(job, separators=(",", ":")).encode()) <= 4096
            assert same(direct(*job), controls[kind](data))
            checked += 1
    assert checked >= 100
    check_expressions(sources)
    worked(sources)
    print(checked, "independent comparisons and all hand examples passed")
