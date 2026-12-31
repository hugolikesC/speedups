"""Validate each batch and obtain independent answers from its JSON values."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def unique_object(pairs):
    result = dict(pairs)
    assert len(result) == len(pairs)
    return result


def scalar(value):
    return type(value) is int and abs(value) <= 1000000


def multiply(left, right):
    columns = tuple(zip(*right))
    return [[sum(x*y for x, y in zip(row, col)) for col in columns] for row in left]


def apply(matrix, vector):
    return [sum(x*y for x, y in zip(row, vector)) for row in matrix]


def step(data):
    assert type(data) is list and len(data) == 3
    state, schedule, ticks = data
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(state) is list and type(schedule) is list and 1 <= len(schedule) <= 16
    d = len(state)
    defects = []
    if not 1 <= d <= 16:
        assert d == 17
        defects.append("overwide")
    for i, x in enumerate(state):
        if not scalar(x):
            assert i == d - 1 and (x is None or x == 1000001)
            defects.append("nullentry" if x is None else "overflow")
    for s, matrix in enumerate(schedule):
        assert type(matrix) is list and len(matrix) == d
        for r, row in enumerate(matrix):
            assert type(row) is list and all(scalar(v) for v in row)
            if len(row) != d + 1:
                assert s == r == 15 and len(row) == d
                defects.append("lostoffset")
    if defects:
        assert len(defects) == 1
        return defects[0], None

    # Compose homogeneous matrices in schedule order, then square the period.
    bottom = [0] * d + [1]
    matrices = [m + [bottom] for m in schedule]
    value = state + [1]
    q, r = divmod(ticks, len(matrices))
    if q:
        power = matrices[0]
        for matrix in matrices[1:]:
            power = multiply(matrix, power)
        while q:
            if q & 1:
                value = apply(power, value)
            q //= 2
            if q:
                power = multiply(power, power)
    for matrix in matrices[:r]:
        value = apply(matrix, value)
    assert value[-1] == 1 and all(abs(x).bit_length() <= 300 for x in value)
    return None, value[:-1]


def walk(data):
    assert type(data) is list and len(data) == 3
    jump, cost, queries = data
    assert all(type(part) is list for part in data)
    n = len(jump)
    assert 1 <= n == len(cost) <= 200000
    assert all(type(x) is int and 0 <= x < n for x in jump)
    assert all(scalar(x) for x in cost)
    assert len(queries) <= 200000
    for pair in queries:
        assert type(pair) is list and len(pair) == 2 and all(type(v) is int for v in pair)
        assert 0 <= pair[0] < n and 0 <= pair[1] <= 10**15
    answers = [[x, 0] for x, _ in queries]
    # Doubling works for both the short paths and the long signed self-loop.
    for bit in range(max((t for _, t in queries), default=0).bit_length()):
        for answer, (_, ticks) in zip(answers, queries):
            if (ticks >> bit) & 1:
                x = answer[0]
                answer[1] += cost[x]
                answer[0] = jump[x]
        cost = [x + cost[y] for x, y in zip(cost, jump)]
        jump = [jump[y] for y in jump]
    return answers


def check_job(job):
    assert type(job) is list and len(job) == 3
    kind, source, data = job
    assert type(kind) is type(source) is str
    assert kind in ("step", "walk", "sum", "ranges")
    if kind in ("step", "walk"):
        assert source == ""
        if kind == "step":
            return step(data)
        return None, walk(data)
    assert type(data) is dict
    if kind == "ranges":
        assert source == "sum((i - j + 1) * 3 - 2 for i in range(n) for j in range(i + 1))"
        assert set(data) == {"n"} and type(data["n"]) is int and 0 <= data["n"] <= 4
        total = 0
        for i in range(data["n"]):
            for j in range(i+1):
                total += (i-j+1)*3-2
        return None, total
    assert source == "sum(row[1] * cue[2] + row[3] for row in bins for cue in calls if cue[0] == row[0])"
    assert set(data) == {"bins", "calls"}
    for table in data.values():
        assert type(table) is list and len(table) <= 16384
        for row in table:
            assert type(row) is list and len(row) == 4 and all(scalar(v) for v in row)
    total = 0
    for cue in data["calls"]:
        for row in data["bins"]:
            if row[0] == cue[0]:
                total += row[1]*cue[2] + row[3]
    return None, total


def main():
    examples = cases()
    assert examples == cases() and type(examples) is tuple and len(examples) == 8
    labels = set()
    valid = mixed = invalid = 0
    for record in examples:
        assert type(record) is tuple and len(record) == 3
        label, raw, expected = record
        assert type(label) is str and label.isascii() and label.islower() and label.isidentifier()
        assert label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) < 40 * 1024
        normalized = raw.replace(b"\r\n", b"\n")
        assert b"\r" not in normalized
        lines = normalized.removesuffix(b"\n").split(b"\n")
        assert 1 <= len(lines) <= 128 and all(line.strip() for line in lines)
        failures = []
        outputs = []
        kinds = set()
        for i, line in enumerate(lines):
            job = json.loads(line, object_pairs_hook=unique_object)
            problem, answer = check_job(job)
            kinds.add(job[0])
            if problem:
                failures.append((i, problem))
            else:
                outputs.append(json.dumps(answer, separators=(",", ":")).encode("ascii") + b"\n")
        if expected is None:
            assert len(lines) >= 3 and failures == [(len(lines)-1, label)]
            invalid += 1
        else:
            assert type(expected) is bytes and not failures and b"".join(outputs) == expected
            valid += 1
            mixed += int(len(kinds) == 4)
    assert valid == invalid == 4 and mixed >= 2


if __name__ == "__main__":
    main()
