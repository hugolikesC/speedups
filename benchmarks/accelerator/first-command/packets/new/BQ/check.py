"""Independent controls for the four depot reports."""

import ast
import inspect
import json
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import RANGES_SOURCE, SUM_SOURCE, direct, generate


def check_sources():
    functions = ast.parse(inspect.getsource(direct))
    calls = [
        node for node in ast.walk(functions)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        and node.func.id == "sum"
    ]
    assert len(calls) == 2
    for text, loops in ((SUM_SOURCE, 2), (RANGES_SOURCE, 3)):
        assert text.isascii() and len(text) <= 280 and text.strip() == text
        assert text.splitlines() == [text] and ";" not in text
        root = ast.parse(text).body[0].value
        assert sum(ast.dump(call) == ast.dump(root) for call in calls) == 1
        assert len(root.args[0].generators) == loops


def scalar(value, low=-10000, high=10000):
    assert type(value) is int and low <= value <= high


def sequence(value, low, high):
    assert type(value) is tuple and low <= len(value) <= high


def receipts(data):
    assert type(data) is dict and data.keys() == {"orders", "tariffs"}
    for table in data.values():
        sequence(table, 1, 18)
        for row in table:
            sequence(row, 4, 4)
            for x in row:
                scalar(x)
    prices = {code: (fee, hourly, rebate) for code, fee, hourly, rebate in data["tariffs"]}
    assert len(prices) == len(data["tariffs"])
    # Price full and discounted launches separately using a model lookup.
    result = 0
    for code, boats, hours, members in data["orders"]:
        assert 0 <= members <= boats
        fee, hourly, rebate = prices[code]
        result += (boats - members) * fee + members * (fee - rebate)
        result += hours * boats * hourly
    return result


def catalogue(data):
    assert type(data) is dict and data.keys() == {"n", "fee", "hourly", "coach"}
    for value in data.values():
        scalar(value)
    n = data["n"]
    scalar(n, 0, 18)
    # The four gaps before, within and after the three selected hours
    # sum to n - 1. Symmetry gives each an average length of (n - 1)/4.
    offers = comb(n + 2, 3)
    return offers * (
        4 * data["fee"] + 2 * (n + 1) * data["hourly"] + (n + 3) * data["coach"]
    ) // 4


def fleet(data):
    sequence(data, 3, 3)
    state, schedule, ticks = data
    sequence(state, 2, 5)
    d = len(state)
    for x in state:
        scalar(x, 0)
    sequence(schedule, 1, 4)
    scalar(ticks, 0, 120)
    quotas = []
    for matrix in schedule:
        sequence(matrix, d, d)
        quota = matrix[1][-1]
        quotas.append(quota)
        for i, row in enumerate(matrix):
            sequence(row, d + 1, d + 1)
            for x in row:
                scalar(x)
            # Verify the transfer rule for every source and destination.
            for j in range(d):
                target = 0 if j in (0, d - 1) else j + 1
                assert row[j] == int(target == i)
            assert row[d] == (-quota if i == 0 else quota if i == 1 else 0)
    # Each outstanding cohort is a recent departure or a surviving
    # initial batch. Conservation gives the remaining stock directly.
    assert min(quotas) >= 0
    assert d * max(*state[1:], *quotas) <= sum(state) <= 10**12
    out = tuple(
        quotas[(ticks - age) % len(quotas)] if age <= ticks else state[age - ticks]
        for age in range(1, d)
    )
    return (sum(state) - sum(out),) + out


def shuttle(data):
    sequence(data, 3, 3)
    nxt, cost, queries = data
    sequence(nxt, 2, 40)
    size = len(nxt)
    sequence(cost, size, size)
    sequence(queries, 1, 16)
    for target, minutes in zip(nxt, cost):
        scalar(target, 0, size - 1)
        scalar(minutes)
    # Build powers of the route independently of literal leg traversal.
    jumps = [tuple(zip(nxt, cost))]
    for _ in range(7):
        old = jumps[-1]
        jumps.append(tuple((old[v][0], t + old[v][1]) for v, t in old))
    result = []
    for query in queries:
        sequence(query, 2, 2)
        dock, legs = query
        scalar(dock, 0, size - 1)
        scalar(legs, 0, 200)
        elapsed = 0
        for bit, block in enumerate(jumps):
            if legs & (1 << bit):
                dock, minutes = block[dock]
                elapsed += minutes
        result.append((dock, elapsed))
    return tuple(result)


def equal(got, expected):
    assert type(got) is type(expected)
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for x, y in zip(got, expected):
            equal(x, y)
    else:
        assert type(got) is int and got == expected


def hand_examples():
    orders = ((42, 2, 3, 1), (41, 1, 2, 0))
    tariffs = ((41, 200, 1000, 50), (42, 300, 1200, 100))
    # Two launches at 3900 cents less one 100-cent rebate, then 2200.
    data = {"orders": orders, "tariffs": tariffs}
    equal(direct("sum", SUM_SOURCE, data), 9900)
    equal(direct("ranges", RANGES_SOURCE, dict(n=5, fee=300, hourly=1000, coach=1200)), 199500)
    schedule = (
        ((1, 0, 1, -3), (0, 0, 0, 3), (0, 1, 0, 0)),
        ((1, 0, 1, -1), (0, 0, 0, 1), (0, 1, 0, 0)),
    )
    # The intermediate state is (4, 3, 2).
    equal(direct("step", "", ((6, 2, 1), schedule, 2)), (5, 1, 3))
    route = ((1, 0, 1), (5, 8, 4), ((2, 3), (1, 0), (0, 2), (2, 3)))
    equal(direct("walk", "", route), ((1, 17), (1, 0), (0, 13), (1, 17)))


def main():
    check_sources()
    hand_examples()
    sources = {"sum": SUM_SOURCE, "ranges": RANGES_SOURCE, "step": "", "walk": ""}
    checks = {"sum": receipts, "ranges": catalogue, "step": fleet, "walk": shuttle}
    checked = 0
    for seed in (-2**83 - 5, 0, 739, 2**100 + 7):
        jobs = generate(seed, 128)
        sequence(jobs, 128, 128)
        for count in (0, 1, 2, 3, 4, 7, 8, 9, 15, 63, 127, 128):
            assert generate(seed, count) == jobs[:count]
        for i in range(len(jobs) - 7):
            assert {job[0] for job in jobs[i:i + 8]} == sources.keys()
        for i in range(0, len(jobs), 4):
            bundle = {kind: data for kind, _, data in jobs[i:i + 4]}
            offer = bundle["ranges"]
            assert any(row[1:3] == (offer["fee"], offer["hourly"]) for row in bundle["sum"]["tariffs"])
        for job in jobs:
            sequence(job, 3, 3)
            kind, text, data = job
            assert type(kind) is type(text) is str and sources[kind] == text
            packet = json.dumps(job, separators=(",", ":"))
            assert len(packet.encode("ascii")) <= 4096
            expected = checks[kind](data)
            equal(direct(*job), expected)
            assert json.dumps(job, separators=(",", ":")) == packet
            checked += 1
    print("Passed", checked, "independent job checks and four hand calculations")


if __name__ == "__main__":
    main()
