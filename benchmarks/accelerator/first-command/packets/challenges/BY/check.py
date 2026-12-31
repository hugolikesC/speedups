"""Verify the fixture subset with small direct sums and finite differences."""

import json
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def range_value(source, n):
    # These four totals have degree at most six in n. The triangular
    # upper limit is affine and therefore raises the degree by at most one.
    if source == "sum(i+1 for i in range(n))":
        assert n < 124
        return sum(range(1, n + 1))
    if source == "sum(15*(i+1)*(j+1)*(k+1) for i in range(n) for j in range(n) for k in range(n))":
        values = [sum(15 * a * b * c for a in range(1, r + 1) for b in range(1, r + 1)
                      for c in range(1, r + 1)) for r in range(7)]
    elif source == "sum(j-7*(i+1)*(i+1)*(i+1)*(i+1) for i in range(n) for j in range(n))":
        values = [sum(j - 7 * (i + 1)**4 for i in range(r) for j in range(r))
                  for r in range(7)]
    elif source == ("sum(17*(j+1)*(k+1)-m for i in range(n) for j in range(i+1) "
                    "for k in range(n) for m in range(n))"):
        values = [sum(17 * (j + 1) * (k + 1) - m for i in range(r)
                      for j in range(i + 1) for k in range(r) for m in range(r))
                  for r in range(7)]
    else:
        assert source == ("sum(i+j+k+p-q+1 for i in range(n) for j in range(n) "
                          "for k in range(n) for p in range(n) for q in range(n))")
        values = [sum(i + j + k + p - q + 1 for i in range(r) for j in range(r)
                      for k in range(r) for p in range(r) for q in range(r))
                  for r in range(7)]
    result = 0
    for degree in range(7):
        result += values[0] * comb(n, degree)
        values = [b - a for a, b in zip(values, values[1:])]
    return result


def numbers(xs):
    assert type(xs) is list
    assert all(type(x) is int and abs(x) <= 1000000 for x in xs)


def walk(nxt, cost, start, ticks):
    jumps = list(zip(nxt, cost))
    total = 0
    while ticks:
        if ticks & 1:
            start, increment = jumps[start]
            total += increment
        jumps = [(jumps[j][0], v + jumps[j][1]) for j, v in jumps]
        ticks >>= 1
    return [start, total]


def evaluate(job):
    assert type(job) is list and len(job) == 3
    kind, source, data = job
    assert type(kind) is str and type(source) is str and source.isascii()
    if kind == "ranges":
        assert type(data) is dict and data.keys() == {"n"}
        n = data["n"]
        assert type(n) is int and 0 <= n <= 10**15
        return range_value(source, n), None

    if kind == "sum":
        assert source == "sum(x[1]*y[2]+x[3] for x in a for y in b if y[0]==x[0])"
        assert type(data) is dict and data.keys() == {"a", "b"}
        widths = []
        for table in data.values():
            assert type(table) is list and 1 <= len(table) <= 16384
            for row in table:
                numbers(row)
                if len(row) != 4:
                    widths.append(len(row))
        if widths:
            assert widths == [3]
            return None, "width"
        return sum(x[1] * y[2] + x[3] for x in data["a"]
                   for y in data["b"] if y[0] == x[0]), None

    assert source == "" and type(data) is list and len(data) == 3
    if kind == "step":
        state, schedule, ticks = data
        numbers(state)
        d = len(state)
        assert 1 <= d <= 16 and type(schedule) is list and 1 <= len(schedule) <= 16
        for matrix in schedule:
            assert type(matrix) is list and len(matrix) == d
            for row in matrix:
                numbers(row)
                assert len(row) == d + 1
        assert type(ticks) is int
        if ticks < 0:
            return None, "negative"
        assert ticks <= 7
        for i in range(ticks):
            matrix = schedule[i % len(schedule)]
            state = [row[-1] + sum(x * y for x, y in zip(state, row)) for row in matrix]
            assert all(x.bit_length() <= 300 for x in state)
        return state, None

    assert kind == "walk"
    nxt, cost, queries = data
    numbers(nxt)
    numbers(cost)
    assert 1 <= len(nxt) == len(cost) <= 200000
    assert all(0 <= j < len(nxt) for j in nxt)
    assert type(queries) is list and len(queries) <= 200000
    answers = []
    for query in queries:
        assert type(query) is list and len(query) == 2
        start, ticks = query
        assert type(ticks) is int and 0 <= ticks <= 10**15 and type(start) is int
        if not 0 <= start < len(nxt):
            assert len(queries) == 1
            return None, "start"
        answers.append(walk(nxt, cost, start, ticks))
    return answers, None


def unique_keys(pairs):
    obj = dict(pairs)
    assert len(obj) == len(pairs)
    return obj


def main():
    batches = cases()
    assert type(batches) is tuple and len(batches) == 8 and batches == cases()
    decoder = json.JSONDecoder(object_pairs_hook=unique_keys)
    labels = set()
    invalid = {"badtick": (2, "negative"), "shortrow": (2, "width"),
               "badstart": (0, "start"), "trailing": (0, "extra")}
    wide = {"alone": 0, "front": 0, "middle": 2, "last": 127}
    mixed = late = 0
    for entry in batches:
        assert type(entry) is tuple and len(entry) == 3
        label, raw, expected = entry
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 16 and label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and len(raw) < 40 * 1024
        text = raw.replace(b"\r\n", b"\n").decode("ascii")
        assert "\r" not in text
        lines = text.removesuffix("\n").split("\n")
        assert 1 <= len(lines) <= 128 and all(lines)
        kinds, errors, values = set(), [], []
        for index, line in enumerate(lines):
            job, end = decoder.raw_decode(line)
            result, problem = evaluate(job)
            if end != len(line):
                assert line[end:] == " []" and problem is None
                problem = "extra"
            if problem is not None:
                errors.append((index, problem))
            kinds.add(job[0])
            values.append(result)
        if label in invalid:
            assert expected is None and errors == [invalid[label]]
            late += len(lines) >= 3 and errors[0][0] == len(lines) - 1
        else:
            assert type(expected) is bytes and not errors
            positions = [i for i, v in enumerate(values)
                         if type(v) is int and v.bit_length() > 64]
            assert positions == [wide[label]]
            large = values[wide[label]]
            assert large.bit_length() == 300 and (large < 0) == (label == "middle")
            correct = "".join(json.dumps(x, separators=(",", ":")) + "\n" for x in values)
            assert expected == correct.encode("ascii")
            mixed += kinds == {"sum", "step", "ranges", "walk"}
    assert labels == invalid.keys() | wide.keys()
    assert mixed == late == 2
    print("Checked all eight batches, exact answer bytes and error locations.")


if __name__ == "__main__":
    main()
