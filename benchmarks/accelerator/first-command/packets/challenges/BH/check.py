"""Check fixture structure and independently derive complete answer lines."""

import json
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


class InvalidStep(ValueError):
    pass


def unique_fields(pairs):
    result = dict(pairs)
    assert len(result) == len(pairs)
    return result


def vector(values, size):
    assert type(values) is list and len(values) == size
    assert all(type(v) is int and abs(v) <= 1000000 for v in values)


def product(left, right):
    columns = list(zip(*right))
    return [[sum(x * y for x, y in zip(row, col)) for col in columns] for row in left]


def apply(matrix, v):
    result = [sum(x * y for x, y in zip(row, v)) for row in matrix]
    assert all(x.bit_length() <= 300 for x in result)
    return result


def step(data):
    state, schedule, ticks = data
    d = len(state)
    assert 1 <= d <= 16
    vector(state, d)
    assert type(ticks) is int
    if not 0 <= ticks <= 10**15:
        raise InvalidStep("ticks")
    assert type(schedule) is list
    if not 1 <= len(schedule) <= 16:
        raise InvalidStep("period")
    for matrix in schedule:
        assert type(matrix) is list and len(matrix) == d
        for row in matrix:
            assert type(row) is list
            if len(row) != d + 1:
                raise InvalidStep("width")
            assert all(type(v) is int for v in row)
            if any(abs(v) > 1000000 for v in row):
                raise InvalidStep("coefficient")
            # These fixtures copy, negate or reset each field. The worst
            # absolute value can increase by at most one offset per tick.
            assert sum(abs(v) for v in row[:-1]) <= 1
    assert (max(map(abs, state)) + 1000000 * ticks).bit_length() <= 300

    # Augment by a fixed last coordinate. Power the ordered product
    # of one period, then apply any remaining matrices individually.
    identity = [[int(i == j) for j in range(d + 1)] for i in range(d + 1)]
    maps = [matrix + [identity[-1]] for matrix in schedule]
    period = identity
    for matrix in maps:
        period = product(matrix, period)
    cycles, tail = divmod(ticks, len(maps))
    v = state + [1]
    while cycles:
        if cycles & 1:
            v = apply(period, v)
        cycles >>= 1
        if cycles:
            period = product(period, period)
    for matrix in maps[:tail]:
        v = apply(matrix, v)
    assert v[-1] == 1
    return v[:-1]


def walk(data):
    nxt, cost, queries = data
    n = len(nxt)
    assert 1 <= n <= 200000 and type(queries) is list and len(queries) <= 200000
    vector(nxt, n)
    vector(cost, n)
    assert all(0 <= dest < n for dest in nxt)
    answers = []
    for query in queries:
        assert type(query) is list and len(query) == 2
        pos, remaining = query
        assert type(pos) is int and 0 <= pos < n
        assert type(remaining) is int and 0 <= remaining <= 10**15
        jump, price = nxt, cost
        total = 0
        while remaining:
            if remaining & 1:
                total += price[pos]
                pos = jump[pos]
            remaining >>= 1
            price = [price[i] + price[jump[i]] for i in range(n)]
            jump = [jump[j] for j in jump]
        answers.append([pos, total])
    return answers


def answer(job):
    assert type(job) is list and len(job) == 3
    kind, source, data = job
    assert type(kind) is type(source) is str
    if kind == "sum":
        assert source == "sum(x[1]*y[2]+x[3] for x in bins for y in packs if y[0]==x[0])"
        assert type(data) is dict and data.keys() == {"bins", "packs"}
        for rows in data.values():
            assert type(rows) is list and len(rows) <= 16384
            for row in rows:
                vector(row, 4)
        return sum(x[1] * y[2] + x[3] for x in data["bins"] for y in data["packs"]
                   if y[0] == x[0])
    if kind == "ranges":
        assert source == "sum(2*(i-j+1) for i in range(n) for j in range(i+1))"
        assert type(data) is dict and data.keys() == {"n"}
        n = data["n"]
        assert type(n) is int and 0 <= n <= 10**15
        # Interpolate the cubic total from four tiny triangular sums.
        values = [sum(2 * (i - j + 1) for i in range(k) for j in range(i + 1))
                  for k in range(4)]
        total = 0
        for order in range(4):
            total += comb(n, order) * values[0]
            values = [b - a for a, b in zip(values, values[1:])]
        return total
    assert source == "" and kind in {"step", "walk"}
    assert type(data) is list and len(data) == 3
    return step(data) if kind == "step" else walk(data)


def main():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and batch == cases()
    invalid = {"missingoffset": "width", "excessoffset": "coefficient",
               "negativeticks": "ticks", "excessphases": "period"}
    labels = set()
    valid = mixed = late = 0
    endings = set()
    for entry in batch:
        assert type(entry) is tuple and len(entry) == 3
        label, raw, expected = entry
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) < 40 * 1024
        normalized = raw.replace(b"\r\n", b"\n")
        assert b"\r" not in normalized
        lines = normalized.removesuffix(b"\n").split(b"\n")
        assert 1 <= len(lines) <= 128 and all(lines)
        replies, errors, kinds = [], [], set()
        for i, line in enumerate(lines):
            job = json.loads(line, object_pairs_hook=unique_fields)
            kinds.add(job[0])
            try:
                result = answer(job)
            except InvalidStep as error:
                errors.append((i, str(error)))
            else:
                replies.append(json.dumps(result, separators=(",", ":")).encode("ascii") + b"\n")
        if label in invalid:
            assert expected is None
            assert errors == [(len(lines) - 1, invalid[label])], label
            late += len(replies) >= 2
        else:
            assert not errors and type(expected) is bytes
            assert b"".join(replies) == expected, label
            valid += 1
            mixed += kinds == {"sum", "ranges", "step", "walk"}
            endings.add((b"\r\n" in raw, raw.endswith(b"\n")))
    assert set(invalid) <= labels and valid == 4 and mixed >= 2 and late >= 2
    assert len(endings) == 4
    print("OK")


if __name__ == "__main__":
    main()
