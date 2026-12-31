"""Recompute the valid outputs and isolate each final-line failure."""

import json
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def unique_keys(pairs):
    data = dict(pairs)
    assert len(data) == len(pairs)
    return data


def integers(row, width, bound=10**6):
    assert type(row) is list and len(row) == width
    assert all(type(v) is int and abs(v) <= bound for v in row)


def multiply(a, b):
    columns = tuple(zip(*b))
    result = [[sum(x*y for x, y in zip(row, col)) for col in columns] for row in a]
    assert all(abs(v).bit_length() <= 300 for row in result for v in row)
    return result


def updates(data):
    state, schedule, count = data
    integers(state, 2)
    assert type(count) is int and 0 <= count <= 10**15
    assert type(schedule) is list and len(schedule) == 2
    for matrix in schedule:
        assert type(matrix) is list and len(matrix) == 2
        for row in matrix:
            integers(row, 3)
    # Compose affine maps as homogeneous matrices instead of assuming
    # that any field gets restored or that offsets cancel.
    vector = [[state[0]], [state[1]], [1]]
    first, second = (matrix + [[0, 0, 1]] for matrix in schedule)
    block = multiply(second, first)
    pairs, odd = divmod(count, 2)
    while pairs:
        if pairs & 1:
            vector = multiply(block, vector)
        pairs >>= 1
        if pairs:
            block = multiply(block, block)
    if odd:
        vector = multiply(first, vector)
    return [vector[0][0], vector[1][0]]


def walks(data):
    links, cost, queries = data
    n = len(links)
    assert 1 <= n <= 200000
    integers(links, n)
    integers(cost, n)
    assert all(0 <= v < n for v in links)
    assert type(queries) is list and len(queries) <= 200000
    powers = [list(zip(links, cost))]
    result = []
    for query in queries:
        integers(query, 2, 10**15)
        x, count = query
        assert 0 <= x < n and 0 <= count <= 10**15
        total = 0
        for bit in range(count.bit_length()):
            if len(powers) == bit:
                old = powers[-1]
                powers.append([(old[y][0], w + old[y][1]) for y, w in old])
            if count & (1 << bit):
                x, amount = powers[bit][x]
                total += amount
        result.append([x, total])
    return result


def answer(request):
    assert type(request) is list and len(request) == 3
    kind, source, data = request
    assert type(kind) is str and type(source) is str
    if kind == "sum":
        assert source == ("sum(lot[1]*fee[1]+lot[2]*fee[2]-lot[3]*fee[3] "
                          "for lot in loads for fee in rates if fee[0]==lot[0])")
        assert type(data) is dict and set(data) == {"loads", "rates"}
        for table in data.values():
            assert type(table) is list and len(table) <= 16384
            for row in table:
                integers(row, 4)
        return sum(lot[1]*fee[1]+lot[2]*fee[2]-lot[3]*fee[3]
                   for lot in data["loads"] for fee in data["rates"] if fee[0] == lot[0])
    if kind == "ranges":
        assert source == "sum((i-j)*(i-j) for i in range(n) for j in range(i+1))"
        assert type(data) is dict and set(data) == {"n"}
        n = data["n"]
        assert type(n) is int and 0 <= n <= 10**15
        # Expand a square in binomial coefficients and sum twice.
        value = 2 * comb(n + 1, 4) + comb(n + 1, 3)
        if n < 30:
            assert value == sum((i-j)**2 for i in range(n) for j in range(i+1))
        return value
    assert source == "" and type(data) is list and len(data) == 3
    assert kind in ("step", "walk")
    return updates(data) if kind == "step" else walks(data)


def lines(raw):
    assert type(raw) is bytes and raw.isascii() and len(raw) < 40 * 1024
    normalized = raw.replace(b"\r\n", b"\n")
    assert b"\r" not in normalized
    parts = normalized.removesuffix(b"\n").split(b"\n")
    assert 1 <= len(parts) <= 128 and all(parts)
    return parts


def repair(line):
    kind, source, data = json.loads(line, object_pairs_hook=unique_keys)
    if kind == "sum":
        bad = data["rates"][-1]
        assert len(bad) == 5 and bad[-1] == 0
        bad.pop()
    elif kind == "ranges":
        assert data["n"] == 10**15 + 1
        data["n"] = 10**15
    elif kind == "step":
        bad = data[1][-1][-1]
        assert len(bad) == 2 and len(data[0]) == 2
        bad.append(0)
    else:
        assert kind == "walk" and data[2][-1][1] == -1
        data[2][-1][1] = 10**15
    return json.dumps([kind, source, data], separators=(",", ":")).encode("ascii")


def check():
    batches = cases()
    assert type(batches) is tuple and len(batches) == 8 and batches == cases()
    names = set()
    endings = set()
    for i, case in enumerate(batches):
        assert type(case) is tuple and len(case) == 3
        label, raw, expected = case
        assert type(label) is str and label.isascii() and label.islower() and label.isidentifier()
        assert label not in names
        names.add(label)
        records = lines(raw)
        assert len(records) == 125 + i // 2
        if i % 2:
            assert expected is None
            good = batches[i-1][1]
            assert good.endswith(b"\n") == raw.endswith(b"\n")
            assert good.count(b"\r\n") == raw.count(b"\r\n")
            assert raw.splitlines(keepends=True)[:-1] == good.splitlines(keepends=True)[:-1]
            assert repair(records[-1]) == lines(good)[-1]
            continue
        endings.add((b"\r\n" in raw, raw.endswith(b"\n")))
        jobs = [json.loads(record, object_pairs_hook=unique_keys) for record in records]
        assert {job[0] for job in jobs} == {"sum", "ranges", "step", "walk"}
        computed = [json.dumps(answer(job), separators=(",", ":")) for job in jobs]
        assert type(expected) is bytes and len(expected) < 40 * 1024
        assert expected == ("\n".join(computed) + "\n").encode("ascii")
    assert len(endings) == 4


if __name__ == "__main__":
    check()
