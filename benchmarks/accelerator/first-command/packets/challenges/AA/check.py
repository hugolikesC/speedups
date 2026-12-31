"""Validate the fixture formats and recompute every valid answer."""

import json
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


class InvalidWalk(ValueError):
    pass


def vector(seq, size):
    assert type(seq) is list and len(seq) == size


def integer(value, lo=-1000000, hi=1000000):
    assert type(value) is int and lo <= value <= hi


def walk(data):
    vector(data, 3)
    nxt, charges, queries = data
    n = len(nxt)
    assert type(nxt) is list and 1 <= n <= 200000
    assert type(charges) is list
    assert type(queries) is list and len(queries) <= 200000
    for dest in nxt:
        integer(dest, 0, n - 1)
    faults = []
    if len(charges) != n:
        faults.append("missing")
    for value in charges:
        assert type(value) is int
        if value > 1000000:
            faults.append("high")
        if value < -1000000:
            faults.append("low")
    for query in queries:
        vector(query, 2)
        start, ticks = query
        integer(start, 0, n - 1)
        assert type(ticks) is int and ticks >= 0
        if ticks > 10**15:
            faults.append("overtime")
    if faults:
        assert len(faults) == 1
        raise InvalidWalk(faults[0])

    # Double the path lengths without assuming any cycle layout.
    jumps = []
    for _ in range(max((ticks for _, ticks in queries), default=0).bit_length()):
        jumps.append((nxt, charges))
        charges = [charges[i] + charges[nxt[i]] for i in range(n)]
        nxt = [nxt[i] for i in nxt]
    answers = []
    for pos, ticks in queries:
        total = 0
        while ticks:
            bit = ticks.bit_length() - 1
            dest, gain = jumps[bit]
            total += gain[pos]
            pos = dest[pos]
            ticks -= 1 << bit
        answers.append([pos, total])
    return answers


def multiply(left, right):
    columns = tuple(zip(*right))
    return [[sum(x * y for x, y in zip(row, col)) for col in columns] for row in left]


def step(data):
    vector(data, 3)
    state, schedule, ticks = data
    d = len(state)
    assert type(state) is list and 1 <= d <= 16
    for value in state:
        integer(value)
    integer(ticks, 0, 10**15)
    assert type(schedule) is list and 1 <= len(schedule) <= 16
    matrices = []
    for phase in schedule:
        vector(phase, d)
        for row in phase:
            vector(row, d + 1)
            for value in row:
                integer(value)
        matrices.append(phase + [[0] * d + [1]])

    # Compose a full schedule in homogeneous coordinates, then square it.
    power = matrices[0]
    for matrix in matrices[1:]:
        power = multiply(matrix, power)
    count, tail = divmod(ticks, len(schedule))
    result = [[x] for x in state + [1]]
    while count:
        if count & 1:
            result = multiply(power, result)
        power = multiply(power, power)
        count >>= 1
    for matrix in matrices[:tail]:
        result = multiply(matrix, result)
    assert result[-1] == [1] and all(abs(x).bit_length() <= 300 for x, in result)
    return [x for x, in result[:-1]]


def reference(job):
    vector(job, 3)
    kind, source, data = job
    assert type(kind) is str and type(source) is str
    if kind == "sum":
        assert source == "sum(x[1] * x[2] * y[1] for x in loads for y in rates if y[0] == x[0])"
        assert type(data) is dict and set(data) == {"loads", "rates"}
        for table in data.values():
            assert type(table) is list and len(table) <= 16384
            for row in table:
                vector(row, 4)
                for value in row:
                    integer(value)
        return sum(x[1] * x[2] * y[1] for x in data["loads"] for y in data["rates"]
                   if y[0] == x[0])
    if kind == "ranges":
        assert source == "sum(j - i for i in range(n) for j in range(i + 1))"
        assert type(data) is dict and set(data) == {"n"}
        n = data["n"]
        integer(n, 0, 10**15)
        # The twice-summed linear polynomial has degree at most three.
        values = [sum(j - i for i in range(k) for j in range(i + 1)) for k in range(5)]
        answer = 0
        for degree in range(4):
            answer += comb(n, degree) * values[0]
            values = [b - a for a, b in zip(values, values[1:])]
        assert values == [0]
        return answer
    assert source == "" and kind in ("step", "walk")
    return step(data) if kind == "step" else walk(data)


def distinct(pairs):
    fields = dict(pairs)
    assert len(fields) == len(pairs)
    return fields


def main():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and cases() == batch
    labels = set()
    mixed = late = valid = 0
    for item in batch:
        assert type(item) is tuple and len(item) == 3
        label, raw, expected = item
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels and len(label) <= 16
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) < 40 * 1024
        assert b"\r" not in raw.replace(b"\r\n", b"")
        rows = raw.splitlines()
        assert 1 <= len(rows) <= 128 and all(rows)
        errors = []
        kinds = set()
        output = []
        for index, row in enumerate(rows):
            job = json.loads(row, object_pairs_hook=distinct)
            try:
                result = reference(job)
            except InvalidWalk as exc:
                errors.append((index, str(exc)))
            else:
                kinds.add(job[0])
                output.append(json.dumps(result, separators=(",", ":")).encode("ascii") + b"\n")
        if expected is None:
            assert len(errors) == 1 and errors[0][1] == label
            late += errors[0][0] == len(rows) - 1 and len(rows) >= 3
        else:
            assert not errors
            assert type(expected) is bytes and len(expected) < 40 * 1024
            assert expected == b"".join(output), label
            valid += 1
            mixed += kinds == {"walk", "step", "sum", "ranges"}
    assert (valid, mixed, late) == (4, 2, 2)


if __name__ == "__main__":
    main()
