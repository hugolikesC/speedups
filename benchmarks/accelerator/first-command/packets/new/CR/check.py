"""Verify the four planning operations by independent calculations."""

import ast
import json
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import INVOICE, WINDOWS, direct, generate


def source_checks():
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    fn, = [node for node in module.body if isinstance(node, ast.FunctionDef)
           and node.name == "direct"]
    returns = {ast.dump(node.value) for node in ast.walk(fn) if isinstance(node, ast.Return)}
    for text in (INVOICE, WINDOWS):
        assert len(text) <= 280 and text.isascii() and text.isprintable()
        assert text == text.strip() and ";" not in text
        expression, = ast.parse(text).body
        assert ast.dump(expression.value) in returns


def integers(values, width):
    assert type(values) is tuple and len(values) == width
    assert all(type(item) is int and abs(item) <= 10000 for item in values)


def invoice(data):
    assert type(data) is dict and set(data) == {"visits", "prices"}
    for rows in data.values():
        assert type(rows) is tuple and 1 <= len(rows) <= 18
        for row in rows:
            integers(row, 4)
    totals = {}
    for zone, *counts in data["visits"]:
        units = totals.setdefault(zone, [0, 0, 0])
        for i, qty in enumerate(counts):
            units[i] += qty
    charges = 0
    for zone, *rates in data["prices"]:
        charges += sum(qty * rate for qty, rate in zip(totals.pop(zone), rates))
    assert not totals
    return charges


def windows(data):
    assert type(data) is dict and set(data) == {"storage", "courier", "callout", "n"}
    integers(tuple(data.values()), 4)
    n = data["n"]
    assert 0 <= n <= 18
    # The four gaps before, between and after the chosen slots sum to n-1.
    # By symmetry each gap totals C(n+2,4) over all C(n+2,3) schedules.
    return comb(n + 2, 3) * data["callout"] + comb(n + 2, 4) * (
        2 * data["storage"] + data["courier"])


def cohorts(data):
    assert type(data) is tuple
    state, schedule, ticks = data
    d = len(state)
    assert 2 <= d <= 5
    integers(state, d)
    assert type(ticks) is int and 0 <= ticks <= 120
    assert type(schedule) is tuple and 1 <= len(schedule) <= 4
    for matrix in schedule:
        assert type(matrix) is tuple and len(matrix) == d
        for j, row in enumerate(matrix):
            integers(row, d + 1)
            expected = tuple(int(i + 1 == j or i == j == d - 1) for i in range(d))
            assert row[:-1] == expected
    waiting = list(state[:-1])
    returned = state[-1]
    for day in range(ticks):
        matrix = schedule[day % len(schedule)]
        intake = matrix[0][-1]
        collected = [-row[-1] for row in matrix[1:]]
        old = sum(waiting) + returned
        survivors = [qty - used for qty, used in zip(waiting, collected)]
        returned += survivors.pop()
        waiting = [intake] + survivors
        assert sum(waiting) + returned == old + intake - sum(collected)
        assert all(0 <= x <= 10**12 for x in waiting + [returned])
    return tuple(waiting + [returned])


def jumps(data):
    assert type(data) is tuple
    nxt, costs, queries = data
    n = len(nxt)
    assert 2 <= n <= 40
    integers(nxt, n)
    integers(costs, n)
    assert all(0 <= x < n for x in nxt)
    assert type(queries) is tuple and 1 <= len(queries) <= 16
    levels = [list(zip(nxt, costs))]
    for _ in range(7):
        prior = levels[-1]
        levels.append([(prior[y][0], charge + prior[y][1]) for y, charge in prior])
    answers = []
    for pair in queries:
        integers(pair, 2)
        x, t = pair
        assert 0 <= x < n and 0 <= t <= 200
        total = 0
        for bit, level in enumerate(levels):
            if t & (1 << bit):
                x, charge = level[x]
                total += charge
        answers.append((x, total))
    return tuple(answers)


def exact(got, expected):
    assert type(got) is type(expected)
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for x, y in zip(got, expected):
            exact(x, y)
    else:
        assert type(got) is int and got == expected


def examples():
    bills = {"visits": ((4, 2, 5, 1), (3, 1, 1, 2)),
             "prices": ((3, 120, 12, 20), (4, 100, 15, 25))}
    assert direct("sum", INVOICE, bills) == invoice(bills) == 300 + 172
    slots = dict(n=2, callout=100, storage=3, courier=800)
    assert direct("ranges", WINDOWS, slots) == windows(slots) == 100 + 903 + 103 + 100
    # Day one leaves 32 fresh, 16 older and 6 returned. Day two returns 10 more.
    matrix = ((0, 0, 0, 32), (1, 0, 0, -14), (0, 1, 1, -6))
    ages = ((30, 12, 0), (matrix,), 2)
    assert direct("step", "", ages) == cohorts(ages) == (32, 18, 16)
    for ticks in (0, 120):
        endpoint = (ages[0], ages[1], ticks)
        exact(direct("step", "", endpoint), cohorts(endpoint))
    trip = ((1, 2, 1), (200, 260, 310), ((0, 4), (1, 0), (0, 4), (2, 3)))
    assert direct("walk", "", trip) == jumps(trip) == ((2, 1030), (1, 0), (2, 1030), (1, 880))


def check_generated():
    checks = {"sum": invoice, "ranges": windows, "step": cohorts, "walk": jumps}
    sources = {"sum": INVOICE, "ranges": WINDOWS, "step": "", "walk": ""}
    for seed in (-17, 0, 1, 2**90 + 43):
        jobs = generate(seed, 128)
        assert type(jobs) is tuple and len(jobs) == 128 and jobs == generate(seed, 128)
        for i in range(121):
            assert {job[0] for job in jobs[i:i+8]} == set(checks)
        serialized = set()
        for job in jobs:
            assert type(job) is tuple and len(job) == 3
            kind, text, data = job
            assert type(kind) is str and type(text) is str and text == sources[kind]
            compact = json.dumps(job, separators=(",", ":")).encode("ascii")
            assert len(compact) <= 4096 and compact not in serialized
            serialized.add(compact)
            expected = checks[kind](data)
            exact(direct(*job), expected)
            assert json.dumps(job, separators=(",", ":")).encode("ascii") == compact
    prefix = generate(97, 128)
    for count in range(129):
        assert generate(97, count) == prefix[:count]
    assert generate(0, 8) != generate(1, 8)


if __name__ == "__main__":
    source_checks()
    examples()
    check_generated()
