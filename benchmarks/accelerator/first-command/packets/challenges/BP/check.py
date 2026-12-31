"""Independent shape checks and answer calculations for the fixed fixtures."""

import json
import re
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


class ShapeError(Exception):
    pass


def number(x, low=-1000000, high=1000000):
    assert type(x) is int and low <= x <= high


def sequence(items, low, high):
    assert type(items) is list and low <= len(items) <= high


def rectangles(rows, width, label):
    assert all(type(row) is list for row in rows)
    if any(len(row) != width for row in rows):
        raise ShapeError(label)


def tables(source, data):
    single = "sum(x[0] for x in a)"
    match = "sum(x[2] * y[3] for x in a for y in b if x[1] == y[0])"
    assert source in (single, match)
    assert type(data) is dict and set(data) == ({"a"} if source == single else {"a", "b"})
    for rows in data.values():
        sequence(rows, 1, 16384)
        rectangles(rows, 4, "rows")
        for row in rows:
            for x in row:
                number(x)
    if source == single:
        return sum(row[0] for row in data["a"])
    total = 0
    for x in data["a"]:
        for y in data["b"]:
            if x[1] == y[0]:
                total += x[2] * y[3]
    return total


def step(data):
    sequence(data, 3, 3)
    initial, schedule, ticks = data
    sequence(initial, 1, 16)
    sequence(schedule, 1, 16)
    number(ticks, 0, 10**15)
    for x in initial:
        number(x)
    d = len(initial)
    for matrix in schedule:
        sequence(matrix, d, d)
        rectangles(matrix, d + 1, "ragged")
        for row in matrix:
            for x in row:
                number(x)
    # A repeated state is reusable only at the same schedule position.
    state = tuple(initial)
    history = []
    seen = {}
    while len(history) < ticks:
        phase = len(history) % len(schedule)
        key = (phase, state)
        if key in seen:
            start = seen[key]
            return list(history[start + (ticks - start) % (len(history) - start)])
        assert len(history) < 32
        seen[key] = len(history)
        history.append(state)
        augmented = state + (1,)
        state = tuple(sum(a * b for a, b in zip(row, augmented)) for row in schedule[phase])
        assert all(x.bit_length() <= 300 for x in state)
    return list(state)


def follow(nxt, costs, start, ticks):
    route = []
    prefix = [0]
    site = start
    while site not in route:
        route.append(site)
        prefix.append(prefix[-1] + costs[site])
        site = nxt[site]
    if ticks < len(route):
        return [route[ticks], prefix[ticks]]
    split = route.index(site)
    laps, tail = divmod(ticks - split, len(route) - split)
    index = split + tail
    return [route[index], prefix[index] + laps * (prefix[-1] - prefix[split])]


def walk(data):
    sequence(data, 3, 3)
    nxt, costs, queries = data
    sequence(nxt, 1, 200000)
    n = len(nxt)
    sequence(costs, n, n)
    sequence(queries, 0, 200000)
    for site in nxt:
        number(site, 0, n - 1)
    for value in costs:
        number(value)
    rectangles(queries, 2, "pairs")
    for start, ticks in queries:
        number(start, 0, n - 1)
        number(ticks, 0, 10**15)
    return [follow(nxt, costs, start, ticks) for start, ticks in queries]


def answer(job):
    assert type(job) is list
    if len(job) != 3:
        assert len(job) == 4
        raise ShapeError("surplus")
    kind, source, data = job
    assert type(kind) is str and type(source) is str and source.isascii()
    if kind == "sum":
        return tables(source, data)
    if kind == "ranges":
        assert source == "sum(j for i in range(n) for j in range(i+1))"
        assert type(data) is dict and set(data) == {"n"}
        n = data["n"]
        number(n, 0, 10**15)
        # A contribution of j counts choices of k with 0 <= k < j < i+1 <= n.
        return comb(n + 1, 3)
    assert kind in ("step", "walk") and source == ""
    return step(data) if kind == "step" else walk(data)


def repair(job, label):
    # With only the extra field removed or the row boundaries restored,
    # the very same payload must otherwise pass all checks.
    if label == "surplus":
        return job[:3]
    data = job[2]
    if label == "pairs":
        rows, width = data[2], 2
    elif label == "ragged":
        rows, width = data[1][0], len(data[0]) + 1
    else:
        assert label == "rows"
        rows, width = data["a"], 4
    flat = [x for row in rows for x in row]
    assert len(flat) == len(rows) * width
    rows[:] = [flat[i:i + width] for i in range(0, len(flat), width)]
    return job


def unique_object(pairs):
    obj = dict(pairs)
    assert len(obj) == len(pairs)
    return obj


def main():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and cases() == batch
    labels = set()
    valid = mixed = late = 0
    frames = set()
    for record in batch:
        assert type(record) is tuple and len(record) == 3
        label, raw, expected = record
        assert type(label) is str and re.fullmatch("[a-z]{1,16}", label)
        assert label not in labels
        labels.add(label)
        assert type(raw) is bytes and 0 < len(raw) < 40 * 1024 and raw.isascii()
        sep = b"\r\n" if b"\r" in raw else b"\n"
        lines = raw.removesuffix(sep).split(sep)
        assert 1 <= len(lines) <= 128
        assert all(line.strip() and b"\r" not in line and b"\n" not in line for line in lines)
        jobs = [json.loads(line, object_pairs_hook=unique_object) for line in lines]
        faults = []
        outputs = []
        for i, job in enumerate(jobs):
            try:
                result = answer(job)
            except ShapeError as error:
                assert error.args == (label,)
                faults.append(i)
                answer(repair(job, label))
            else:
                outputs.append(json.dumps(result, separators=(",", ":")).encode("ascii") + b"\n")
        if expected is None:
            assert len(faults) == 1
            if len(jobs) >= 3 and faults[0] == len(jobs) - 1:
                late += 1
        else:
            assert type(expected) is bytes and not faults and expected == b"".join(outputs)
            valid += 1
            frames.add((sep, raw.endswith(sep)))
            if {job[0] for job in jobs} == {"sum", "ranges", "step", "walk"}:
                mixed += 1
    assert valid == 4 and mixed == 2 and late == 2 and len(frames) == 4


if __name__ == "__main__":
    main()
