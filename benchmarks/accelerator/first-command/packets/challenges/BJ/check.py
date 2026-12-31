"""Verify the raw batches as data without invoking a command."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def unique_object(items):
    result = dict(items)
    assert len(result) == len(items)
    return result


def integer(value, low=0, high=10**15):
    assert type(value) is int and low <= value <= high


def row(values, length):
    assert type(values) is list and len(values) == length
    for v in values:
        integer(v, -10**6, 10**6)


def check_sum(source, tables):
    assert type(tables) is dict and 1 <= len(tables) <= 8
    for records in tables.values():
        assert type(records) is list and len(records) <= 16384
        for record in records:
            row(record, 4)
    if source == "sum(j[0]*j[1]-j[2] for j in fees)":
        assert set(tables) == {"fees"}
        return sum(a * b - c for a, b, c, _ in tables["fees"])
    assert source == "sum(p[1]*(v[2]-p[2]) for p in packs for v in vans if v[0]==p[0])"
    assert set(tables) == {"packs", "vans"}
    total = 0
    for code, qty, size, _ in tables["packs"]:
        for tag, _, space, _ in tables["vans"]:
            if tag == code:
                total += qty * (space - size)
    return total


def check_ranges(source, data):
    assert type(data) is dict and set(data) == {"n"}
    n = data["n"]
    integer(n)
    if source == "sum(i+1 for i in range(n))":
        # Pair the first and last numbers, then count an odd middle term.
        pairs, odd = divmod(n, 2)
        return pairs * (n + 1) + odd * (pairs + 1)
    assert n <= 128
    if source == "sum(x*x-x for x in range(n))":
        return sum(i * (i - 1) for i in range(n))
    assert source == "sum(i-j for i in range(n) for j in range(i+1))"
    return sum(i - j for i in range(n) for j in range(i + 1))


def multiply(a, b):
    columns = list(zip(*b))
    return [[sum(x * y for x, y in zip(r, c)) for c in columns] for r in a]


def check_step(data):
    state, schedule, ticks = data
    integer(ticks)
    d = len(state)
    assert 1 <= d <= 16 and type(schedule) is list and 1 <= len(schedule) <= 16
    row(state, d)
    identity = [[int(i == j) for j in range(d + 1)] for i in range(d + 1)]
    cycle = identity
    for matrix in schedule:
        assert type(matrix) is list and len(matrix) == d
        for r in matrix:
            row(r, d + 1)
        cycle = multiply(matrix + [identity[-1]], cycle)
    vector = [[v] for v in state + [1]]
    laps, tail = divmod(ticks, len(schedule))
    while laps:
        if laps & 1:
            vector = multiply(cycle, vector)
        cycle = multiply(cycle, cycle)
        laps //= 2
    for matrix in schedule[:tail]:
        vector = multiply(matrix + [identity[-1]], vector)
    assert all(v.bit_length() <= 300 for v, in vector)
    return [v for v, in vector[:-1]]


def check_walk(data):
    nxt, costs, queries = data
    n = len(nxt)
    assert type(nxt) is list and 1 <= n <= 200000
    assert type(queries) is list and len(queries) <= 200000
    row(costs, n)
    for dest in nxt:
        integer(dest, 0, n - 1)
    jumps = [list(zip(nxt, costs))]
    answers = []
    for query in queries:
        assert type(query) is list and len(query) == 2
        start, ticks = query
        integer(start, 0, n - 1)
        integer(ticks)
        while len(jumps) < ticks.bit_length():
            prev = jumps[-1]
            jumps.append([(prev[j][0], cost + prev[j][1]) for j, cost in prev])
        value = 0
        for bit, jump in enumerate(jumps):
            if ticks & (1 << bit):
                start, increment = jump[start]
                value += increment
        answers.append([start, value])
    return answers


def inspect(job):
    assert type(job) is list and len(job) == 3
    kind, source, data = job
    assert type(kind) is str and type(source) is str and source.isascii()
    if kind == "sum":
        return check_sum(source, data)
    if kind == "ranges":
        return check_ranges(source, data)
    assert kind in ("step", "walk") and source == "" and type(data) is list
    return check_step(data) if kind == "step" else check_walk(data)


def decode(line):
    return json.loads(line, object_pairs_hook=unique_object)


def invalid(label, lines):
    assert 3 <= len(lines) <= 129
    for line in lines[:-1]:
        inspect(decode(line))
    tail = lines[-1]
    if label == "overfull":
        assert len(lines) == 129
        inspect(decode(tail))
        return
    assert len(lines) <= 128
    if label == "negative":
        job = decode(tail)
        assert job[0] == "step" and job[2][2] == -1
        job[2][2] = 0
        inspect(job)
        return
    assert label in ("truncated", "trailing")
    try:
        decode(tail)
    except json.JSONDecodeError:
        inspect(decode(tail + b"]" if label == "truncated" else tail[:-1]))
    else:
        raise AssertionError("expected malformed final line")


def main():
    records = cases()
    assert type(records) is tuple and len(records) == 8 and records == cases()
    labels = set()
    good = mixed = 0
    for record in records:
        assert type(record) is tuple and len(record) == 3
        label, raw, expected = record
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        assert type(raw) is bytes and 0 < len(raw) < 40 * 1024 and raw.isascii()
        assert not raw.endswith((b"\r", b"\n"))
        lines = raw.replace(b"\r\n", b"\n").split(b"\n")
        assert all(line.strip() and b"\r" not in line for line in lines)
        if expected is None:
            invalid(label, lines)
            continue
        assert type(expected) is bytes and 1 <= len(lines) <= 128
        jobs = [decode(line) for line in lines]
        answers = [inspect(job) for job in jobs]
        output = "".join(json.dumps(v, separators=(",", ":")) + "\n" for v in answers)
        assert output.encode("ascii") == expected, label
        good += 1
        mixed += len({job[0] for job in jobs}) == 4
    assert good == 4 and mixed >= 2


if __name__ == "__main__":
    main()
