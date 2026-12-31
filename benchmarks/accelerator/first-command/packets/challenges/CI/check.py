"""Check the eight fixed examples with literal arithmetic and bounded walks."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def _object(pairs):
    result = dict(pairs)
    assert len(result) == len(pairs)
    return result


def _row(row, width, errors):
    assert type(row) is list and len(row) == width
    for x in row:
        assert type(x) is int
        if abs(x) > 1_000_000:
            errors.append(x)


def _sum(source, data, errors):
    assert type(data) is dict and 1 <= len(data) <= 8
    for table in data.values():
        assert type(table) is list and len(table) <= 16384
        for row in table:
            _row(row, 4, errors)
    if set(data) == {"loads", "slots"}:
        assert source == "sum((p[1]-q[1])*(p[2]+q[2])+p[3]*q[3] for p in loads for q in slots if q[0]==p[0])"
        return sum((p[1] - q[1]) * (p[2] + q[2]) + p[3] * q[3]
                   for p in data["loads"] for q in data["slots"] if q[0] == p[0])
    if set(data) == {"limits", "samples"}:
        assert source == "sum(x[1]*y[1] for x in limits for y in samples if y[0]<x[0])"
        return sum(x[1] * y[1] for x in data["limits"] for y in data["samples"]
                   if y[0] < x[0])
    if set(data) == {"terms"}:
        assert source == "sum(z[0]*z[1]*z[2]*z[3] for z in terms)"
        return sum(a * b * c * d for a, b, c, d in data["terms"])
    assert set(data) == {"cuts", "bins"}
    assert source == "sum(v[1]*w[1] for v in cuts for w in bins if w[0]<=v[0])"
    return sum(v[1] * w[1] for v in data["cuts"] for w in data["bins"]
               if w[0] <= v[0])


def _step(state, schedule, ticks, errors):
    d = len(state)
    assert 1 <= d <= 16 and type(schedule) is list and 1 <= len(schedule) <= 16
    _row(state, d, errors)
    for matrix in schedule:
        assert type(matrix) is list and len(matrix) == d
        for row in matrix:
            _row(row, d + 1, errors)
    assert type(ticks) is int and 0 <= ticks <= 3
    for index in range(ticks):
        vector = state + [1]
        state = [sum(a * b for a, b in zip(row, vector))
                 for row in schedule[index % len(schedule)]]
        assert all(x.bit_length() <= 300 for x in state)
    return state


def _walk(nxt, cost, queries, errors):
    n = len(nxt)
    assert type(nxt) is list and 1 <= n <= 200000
    assert all(type(j) is int and 0 <= j < n for j in nxt)
    _row(cost, n, errors)
    assert type(queries) is list and len(queries) <= 200000
    answers = []
    for query in queries:
        assert type(query) is list and len(query) == 2
        start, ticks = query
        assert type(start) is int and 0 <= start < n
        assert type(ticks) is int and 0 <= ticks <= 10**15
        jump, amount = nxt, cost
        position, total = start, 0
        while ticks:
            if ticks & 1:
                total += amount[position]
                position = jump[position]
            amount = [x + amount[y] for x, y in zip(amount, jump)]
            jump = [jump[y] for y in jump]
            ticks >>= 1
        answers.append([position, total])
    return answers


def _answer(job, errors):
    assert type(job) is list and len(job) == 3
    kind, source, data = job
    assert type(kind) is str and type(source) is str and source.isascii()
    if kind == "sum":
        return _sum(source, data, errors)
    if kind == "ranges":
        assert type(data) is dict and set(data) == {"n"}
        n = data["n"]
        assert type(n) is int and 0 <= n <= 6
        if source == "sum(i*i for i in range(n))":
            return sum(i * i for i in range(n))
        assert source == "sum(j-i for i in range(n) for j in range(i+1))"
        return sum(j - i for i in range(n) for j in range(i + 1))
    assert source == "" and type(data) is list and len(data) == 3
    if kind == "step":
        return _step(*data, errors)
    assert kind == "walk"
    return _walk(*data, errors)


def main():
    batches = cases()
    assert type(batches) is tuple and len(batches) == 8 and batches == cases()
    faults = {"lowrow": (3, "sum", -1000001), "highrow": (3, "sum", 1000001),
              "coefficient": (0, "step", -1000001), "unvisited": (0, "walk", 1000001)}
    labels = set()
    valid = mixed = late = 0
    for case in batches:
        assert type(case) is tuple and len(case) == 3
        label, raw, expected = case
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels and len(label) <= 16
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) < 40 * 1024
        lines = raw.replace(b"\r\n", b"\n").removesuffix(b"\n").split(b"\n")
        assert 1 <= len(lines) <= 128 and all(lines)
        bad, output, kinds = [], [], set()
        for i, line in enumerate(lines):
            assert b"\r" not in line
            job = json.loads(line, object_pairs_hook=_object)
            errors = []
            value = _answer(job, errors)
            kinds.add(job[0])
            bad.extend((i, job[0], e) for e in errors)
            output.append(json.dumps(value, separators=(",", ":")).encode("ascii") + b"\n")
        if label in faults:
            assert expected is None and bad == [faults[label]], (label, bad)
            late += len(lines) >= 3 and bad[0][0] == len(lines) - 1
        else:
            assert not bad and type(expected) is bytes
            assert expected == b"".join(output), label
            valid += 1
            mixed += kinds == {"sum", "ranges", "step", "walk"}
    assert faults.keys() <= labels and (valid, mixed, late) == (4, 2, 2)
    print("OK")


if __name__ == "__main__":
    main()
