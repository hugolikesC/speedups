"""Verify fixture shapes and output bytes without invoking a command."""

import json
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from stress import cases


def unique(pairs):
    result = dict(pairs)
    assert len(result) == len(pairs)
    return result


def vector(row, width):
    return (type(row) is list and len(row) == width and
            all(type(v) is int and abs(v) <= 1000000 for v in row))


def ticks(value):
    return type(value) is int and 0 <= value <= 10**15


def advance(state, phases, count):
    size = len(state)
    assert 1 <= size <= 16 and vector(state, size) and ticks(count)
    assert type(phases) is list
    if not 1 <= len(phases) <= 16:
        raise ValueError("phase count")
    for matrix in phases:
        assert type(matrix) is list and len(matrix) == size
        if any(not vector(row, size + 1) for row in matrix):
            raise ValueError("row width")
    assert count <= 16  # All fixture matrix runs are short.
    for i in range(count):
        before = state + [1]
        state = [sum(x*y for x, y in zip(row, before)) for row in phases[i % len(phases)]]
        assert all(abs(x).bit_length() <= 300 for x in state)
    return state


def walk(nxt, cost, queries):
    n = len(nxt)
    assert type(nxt) is list and 1 <= n <= 200000 and vector(cost, n)
    if any(type(v) is not int or not 0 <= v < n for v in nxt):
        raise ValueError("successor")
    assert type(queries) is list and len(queries) <= 200000
    for pair in queries:
        assert type(pair) is list and len(pair) == 2 and ticks(pair[1])
        if type(pair[0]) is not int or not 0 <= pair[0] < n:
            raise ValueError("start")
    # Each doubling composes two identical blocks of departures.
    answers = [[start, 0] for start, _ in queries]
    bits = max((k for _, k in queries), default=0).bit_length()
    for bit in range(bits):
        for answer, (_, k) in zip(answers, queries):
            if k & (1 << bit):
                answer[1] += cost[answer[0]]
                answer[0] = nxt[answer[0]]
        cost = [value + cost[dest] for value, dest in zip(cost, nxt)]
        nxt = [nxt[dest] for dest in nxt]
    return answers


def reference(job):
    assert type(job) is list and len(job) == 3
    kind, source, data = job
    assert type(kind) is type(source) is str
    if kind == "sum":
        assert source == "sum(p[1] * q[2] for p in lots for q in bins if q[0] == p[0])"
        assert type(data) is dict and data.keys() == {"lots", "bins"}
        for table in data.values():
            assert type(table) is list and len(table) <= 16384
            assert all(vector(row, 4) for row in table)
        total = 0
        for left in data["lots"]:
            for right in data["bins"]:
                if left[0] == right[0]:
                    total += left[1] * right[2]
        return total
    if kind == "ranges":
        assert source == "sum(j + 1 for i in range(n) for j in range(i + 1))"
        assert type(data) is dict and data.keys() == {"n"} and ticks(data["n"])
        n = data["n"]
        return n * (n+1) * (n+2) // 6
    assert source == "" and type(data) is list and len(data) == 3
    if kind == "step":
        return advance(*data)
    assert kind == "walk"
    return walk(*data)


def main():
    failures = {"noschedule": "phase count", "badlink": "successor",
                "shortrow": "row width", "badstart": "start"}
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8
    labels = set()
    mixed = late = valid = 0
    for case in batch:
        assert type(case) is tuple and len(case) == 3
        label, raw, expected = case
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) < 40 * 1024
        assert b"\r" not in raw.replace(b"\r\n", b"")
        lines = raw.splitlines()
        assert 1 <= len(lines) <= 128 and all(row.strip() for row in lines)
        jobs = [json.loads(line, object_pairs_hook=unique) for line in lines]
        errors, output = [], []
        for i, job in enumerate(jobs):
            try:
                answer = reference(job)
            except ValueError as error:
                errors.append((i, str(error)))
            else:
                output.append(json.dumps(answer, separators=(",", ":")).encode("ascii") + b"\n")
        if label in failures:
            assert expected is None and errors == [(len(jobs)-1, failures[label])]
            late += len(jobs) >= 3
        else:
            assert type(expected) is bytes and not errors and expected == b"".join(output)
            valid += 1
            mixed += {j[0] for j in jobs} == {"sum", "ranges", "step", "walk"}
    assert labels.issuperset(failures) and valid == 4 and mixed >= 2 and late == 2
    print("All checks passed.")


if __name__ == "__main__":
    main()
