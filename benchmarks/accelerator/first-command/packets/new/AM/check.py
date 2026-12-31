"""Structural and independent arithmetic checks for the mixed railway job."""

import ast
import inspect
import json
import sys
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import EXCURSIONS, TRANSFERS, direct, generate


def check_sources():
    tree = ast.parse(inspect.getsource(direct))
    sums = {
        ast.dump(node.value) for node in ast.walk(tree)
        if isinstance(node, ast.Return) and isinstance(node.value, ast.Call)
        and isinstance(node.value.func, ast.Name) and node.value.func.id == "sum"
    }
    assert len(sums) == 2
    for source in (TRANSFERS, EXCURSIONS):
        assert source.isascii() and source.isprintable() and len(source) <= 280
        assert source == source.strip() and ";" not in source
        assert ast.dump(ast.parse(source, mode="eval").body) in sums


def check_scalars(value):
    if type(value) is tuple:
        for item in value:
            check_scalars(item)
    elif type(value) is dict:
        for name, item in value.items():
            assert type(name) is str
            check_scalars(item)
    else:
        assert type(value) is int and -10000 <= value <= 10000


def reference(kind, source, data):
    check_scalars(data)
    if kind == "sum":
        assert source == TRANSFERS and set(data) == {"trains", "buses"}
        for table in data.values():
            assert type(table) is tuple and 1 <= len(table) <= 18
            assert all(type(row) is tuple and len(row) == 4 for row in table)
        total = 0
        for departure, days, _, _ in data["trains"]:
            for _, riders, ready, _ in data["buses"]:
                if departure >= ready:
                    for _ in range(days * riders):
                        total += departure - ready
        return total
    if kind == "ranges":
        assert source == EXCURSIONS
        assert set(data) == {"n", "ride", "dwell", "extra", "photo"}
        assert 0 <= data["n"] <= 18
        total = 0
        spacing = data["ride"] + data["dwell"]
        for origin, middle, destination in combinations(range(data["n"] + 1), 3):
            arrival = destination * spacing - data["dwell"]
            departure = origin * spacing
            total += arrival - departure + data["photo"] + (middle - 1) * data["extra"]
        return total

    assert source == "" and type(data) is tuple and len(data) == 3
    if kind == "step":
        state, roster, ticks = data
        d = len(state)
        assert type(state) is tuple and 2 <= d <= 5
        assert type(roster) is tuple and 1 <= len(roster) <= 4
        assert 0 <= ticks <= 120
        for matrix in roster:
            assert type(matrix) is tuple and len(matrix) == d
            assert all(type(row) is tuple and len(row) == d + 1 for row in matrix)
        for tick in range(ticks):
            rows = roster[tick % len(roster)]
            old = state + (1,)
            state = tuple(sum(a*b for a, b in zip(row, old)) for row in rows)
            assert all(abs(value) <= 10**12 for value in state)
        return state

    assert kind == "walk"
    route, minutes, queries = data
    assert all(type(part) is tuple for part in data)
    assert 2 <= len(route) == len(minutes) <= 40
    assert all(0 <= dest < len(route) for dest in route)
    assert 1 <= len(queries) <= 16
    answers = []
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        station, hops = pair
        assert 0 <= station < len(route) and 0 <= hops <= 200
        path = [station]
        while len(path) <= hops:
            path.append(route[path[-1]])
        answers.append((path[-1], sum(minutes[p] for p in path[:-1])))
    return tuple(answers)


def equal(answer, expected):
    assert type(answer) is type(expected)
    if type(expected) is tuple:
        assert len(answer) == len(expected)
        for a, b in zip(answer, expected):
            equal(a, b)
    else:
        assert type(answer) is int and answer == expected


def crosscheck(group):
    by_kind = {kind: data for kind, _, data in group}
    state, roster, _ = by_kind["step"]
    circuit = roster[0][-2][-1]
    offer = by_kind["ranges"]
    route, minutes, requests = by_kind["walk"]
    assert requests[0] == (0, 2 * offer["n"])
    assert sum(minutes[:requests[0][1]]) == circuit
    assert all(matrix[-2][-1] == circuit for matrix in roster)
    departures = by_kind["sum"]["trains"]
    assert departures[0][0] == state[0]
    for i, (departure, _, unit, ready) in enumerate(departures):
        assert ready == departure + circuit
        assert unit == i % (len(state) - 2) + 1
        if i:
            assert departure - departures[i-1][0] == roster[(i-1) % len(roster)][0][-1]


def check_batch(seed, count):
    jobs = generate(seed, count)
    assert type(jobs) is tuple and len(jobs) == count
    assert jobs == generate(seed, count)
    for job in jobs:
        assert type(job) is tuple and len(job) == 3
        assert type(job[0]) is str and type(job[1]) is str
        raw = json.dumps(job, separators=(",", ":")).encode("ascii")
        assert len(raw) <= 4096
        expected = reference(*job)
        equal(direct(*job), expected)
        assert json.dumps(job, separators=(",", ":")).encode("ascii") == raw
    for i in range(count - 7):
        assert {job[0] for job in jobs[i:i+8]} == {"walk", "step", "sum", "ranges"}
    for i in range(0, count - 3, 4):
        crosscheck(jobs[i:i+4])
    return jobs


def hand_cases():
    connections = {
        "buses": ((8, 3, 10, 1), (11, 2, 15, 2)),
        "trains": ((10, 2, 1, 30), (20, 3, 2, 40)),
    }
    assert direct("sum", TRANSFERS, connections) == 120
    options = dict(n=3, ride=5, dwell=1, photo=4, extra=2)
    assert direct("ranges", EXCURSIONS, options) == 15 + 21 + 23 + 17
    matrix = ((1, 0, 0, 0, 12), (0, 0, 1, 0, 0),
              (1, 0, 0, 0, 24), (1, -1, 0, 1, 0))
    start = (10, 8, 22, 0)
    assert direct("step", "", (start, (matrix,), 0)) == start
    assert direct("step", "", (start, (matrix,), 3)) == (46, 46, 58, 2)
    route = ((1, 2, 0, 0), (5, 6, 7, 2), ((3, 4), (2, 0), (0, 2), (3, 4)))
    assert direct("walk", "", route) == ((0, 20), (2, 0), (2, 11), (0, 20))


if __name__ == "__main__":
    check_sources()
    hand_cases()
    complete = check_batch(-81, 128)
    for count in (0, 1, 3, 4, 7, 8, 11, 17):
        assert check_batch(-81, count) == complete[:count]
    assert check_batch(0, 43) != complete[:43]
    check_batch(2**123 + 91, 105)
