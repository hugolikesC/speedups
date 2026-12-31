"""Validate the eight fixtures without invoking the command under test."""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


class Invalid(Exception):
    pass


def distinct(pairs):
    obj = dict(pairs)
    assert len(obj) == len(pairs)
    return obj


def vector(row):
    assert type(row) is list
    assert all(type(v) is int and abs(v) <= 1000000 for v in row)


def tables(source, data):
    assert type(data) is dict and 1 <= len(data) <= 8
    for name, rows in data.items():
        assert re.fullmatch("[a-z]+", name)
        assert type(rows) is list and len(rows) <= 16384
        for row in rows:
            vector(row)
            if len(row) != 4:
                raise Invalid("width")
    if set(data) == {"orders", "bins", "zones"}:
        assert source == (
            "sum((a[3] - b[3]) * c[3] for a in orders for b in bins if b[0] == a[0] "
            "for c in zones if c[1] == a[1])"
        )
        return sum((a[3] - b[3]) * c[3] for a in data["orders"]
                   for b in data["bins"] for c in data["zones"]
                   if b[0] == a[0] and c[1] == a[1])
    if set(data) == {"leftrows", "rightrows"}:
        strict = "sum(a[0] * b[0] for a in leftrows for b in rightrows if b[0] < a[0])"
        inclusive = "sum(a[0] * b[0] for a in leftrows for b in rightrows if b[0] <= a[0])"
        assert source in (strict, inclusive)
        return sum(a[0] * b[0] for a in data["leftrows"] for b in data["rightrows"]
                   if b[0] < a[0] or (source == inclusive and b[0] == a[0]))
    if set(data) == {"lots", "cuts"}:
        assert source == "sum(7 for x in lots for y in cuts if y[2] != x[1])"
        return sum(7 for x in data["lots"] for y in data["cuts"] if y[2] != x[1])
    assert set(data) == {"red", "blue", "green", "gold"}
    assert source == (
        "sum(a[2] * b[3] + c[2] - d[1] for a in red for b in blue if b[0] == a[0] "
        "for c in green if c[1] >= b[1] for d in gold if d[2] > c[0])"
    )
    return sum(a[2] * b[3] + c[2] - d[1] for a in data["red"]
               for b in data["blue"] for c in data["green"] for d in data["gold"]
               if b[0] == a[0] and c[1] >= b[1] and d[2] > c[0])


def advance(data):
    state, matrices, ticks = data
    vector(state)
    d = len(state)
    assert 1 <= d <= 16 and type(matrices) is list and 1 <= len(matrices) <= 16
    for matrix in matrices:
        assert type(matrix) is list and len(matrix) == d
        for row in matrix:
            vector(row)
            assert len(row) == d + 1
    assert type(ticks) is int and ticks <= 10**15
    if ticks < 0:
        raise Invalid("ticks")

    def multiply(a, b):
        return [[sum(x * y for x, y in zip(row, col)) for col in zip(*b)] for row in a]

    # Homogeneous coordinates let one binary power cover all complete periods.
    ident = [[int(i == j) for j in range(d + 1)] for i in range(d + 1)]
    lifted = [matrix + [ident[-1]] for matrix in matrices]
    power = ident
    for matrix in lifted:
        power = multiply(matrix, power)
    column = [[v] for v in state + [1]]
    periods, rest = divmod(ticks, len(matrices))
    while periods:
        if periods & 1:
            column = multiply(power, column)
        power = multiply(power, power)
        periods >>= 1
    for matrix in lifted[:rest]:
        column = multiply(matrix, column)
    assert all(abs(v).bit_length() <= 300 for v, in column)
    return [v for v, in column[:-1]]


def walk(data):
    nxt, costs, queries = data
    n = len(nxt)
    assert type(nxt) is list and 1 <= n <= 200000
    assert all(type(i) is int and 0 <= i < n for i in nxt)
    vector(costs)
    assert len(costs) == n
    assert type(queries) is list and len(queries) <= 200000
    results = []
    for q in queries:
        assert type(q) is list and len(q) == 2
        pos, ticks = q
        assert type(pos) is int and type(ticks) is int and 0 <= ticks <= 10**15
        if not 0 <= pos < n:
            raise Invalid("start")
        jump, charge = nxt, costs
        total = 0
        while ticks:
            if ticks & 1:
                total += charge[pos]
                pos = jump[pos]
            charge = [charge[j] + charge[jump[j]] for j in range(n)]
            jump = [jump[j] for j in jump]
            ticks >>= 1
        results.append([pos, total])
    return results


def read(line):
    try:
        job = json.loads(line, object_pairs_hook=distinct)
    except json.JSONDecodeError as error:
        raise Invalid("json") from error
    assert type(job) is list and len(job) == 3
    kind, source, data = job
    assert type(kind) is str and type(source) is str
    if kind == "sum":
        return tables(source, data)
    if kind == "ranges":
        assert source == "sum((i + 1) * (j + 1) for i in range(n) for j in range(i))"
        assert type(data) is dict and set(data) == {"n"}
        n = data["n"]
        assert type(n) is int and 0 <= n <= 4
        return sum((i + 1) * (j + 1) for i in range(n) for j in range(i))
    assert type(data) is list and len(data) == 3 and source == ""
    assert kind in ("walk", "step")
    return walk(data) if kind == "walk" else advance(data)


def repair(label, line):
    """Correct a single defect to make hidden secondary errors visible."""
    if label == "trailing":
        assert line.endswith(b" null")
        return line[:-5]
    job = json.loads(line)
    if label == "ragged":
        job[2]["zones"][1].append(-4)
    elif label == "badstart":
        job[2][2][1][0] = 1
    elif label == "negative":
        job[2][2] = 0
    else:
        raise AssertionError(label)
    return json.dumps(job, separators=(",", ":")).encode("ascii")


def check():
    faults = {"ragged": (3, "width"), "badstart": (3, "start"),
              "negative": (0, "ticks"), "trailing": (0, "json")}
    batches = cases()
    assert type(batches) is tuple and len(batches) == 8 and batches == cases()
    seen = set()
    mixed = late = valid = 0
    for batch in batches:
        assert type(batch) is tuple and len(batch) == 3
        label, raw, expected = batch
        assert type(label) is str and re.fullmatch("[a-z]{1,16}", label)
        assert label not in seen
        seen.add(label)
        assert type(raw) is bytes and raw.isascii() and len(raw) < 40960
        assert b"\r" not in raw.replace(b"\r\n", b"")
        lines = raw.splitlines()
        assert 1 <= len(lines) <= 128 and all(lines)
        errors, out, kinds = [], [], set()
        for index, line in enumerate(lines):
            try:
                answer = read(line)
            except Invalid as error:
                errors.append((index, str(error)))
            else:
                out.append(json.dumps(answer, separators=(",", ":")).encode("ascii") + b"\n")
                kinds.add(json.loads(line)[0])
        if label in faults:
            assert errors == [faults[label]] and expected is None
            read(repair(label, lines[errors[0][0]]))
            late += errors[0][0] == len(lines) - 1 and len(lines) >= 3
        else:
            assert not errors and type(expected) is bytes and expected == b"".join(out)
            valid += 1
            mixed += kinds == {"sum", "ranges", "step", "walk"}
    assert valid == 4 and mixed == 2 and late == 2
    print("Verified eight batches including all valid answers and four isolated errors")


if __name__ == "__main__":
    check()
