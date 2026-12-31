"""Check the fixture shapes and reconstruct every answer without a command."""

import json
from math import comb
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


H = 10**15


def unique_object(items):
    fields = dict(items)
    assert len(fields) == len(items)
    return fields


def compact(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def vector(row, size):
    assert type(row) is list and len(row) == size
    assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)


def validate(job):
    assert type(job) is list and len(job) == 3
    kind, source, data = job
    assert type(kind) is type(source) is str and source.isascii()
    if kind == "sum":
        assert source == ("sum((x[1]-y[1])*x[2]*y[2]+x[3]*y[3] "
                          "for x in tasks for y in rates if y[0]==x[0])")
        assert type(data) is dict and data.keys() == {"tasks", "rates"}
        for table in data.values():
            assert type(table) is list and len(table) <= 16384
            for row in table:
                vector(row, 4)
    elif kind == "ranges":
        assert source == "sum((j-i)*(j+i) for i in range(n) for j in range(i+1))"
        assert type(data) is dict and data.keys() == {"n"} and type(data["n"]) is int
        if not 0 <= data["n"] <= H:
            return "range limit"
    elif kind == "step":
        assert source == "" and type(data) is list and len(data) == 3
        state, schedule, ticks = data
        d = len(state)
        assert 1 <= d <= 16
        vector(state, d)
        assert type(schedule) is list and 1 <= len(schedule) <= 16
        assert type(ticks) is int
        bad_rows = 0
        for matrix in schedule:
            assert type(matrix) is list and len(matrix) == d
            for row in matrix:
                vector(row, len(row))
                bad_rows += len(row) != d + 1
        if bad_rows:
            assert bad_rows == 1 and 0 <= ticks <= H
            return "row length"
        if not 0 <= ticks <= H:
            return "step limit"
    else:
        assert kind == "walk" and source == "" and type(data) is list and len(data) == 3
        nxt, cost, queries = data
        n = len(nxt)
        assert type(nxt) is list and 1 <= n <= 200000
        assert all(type(i) is int and 0 <= i < n for i in nxt)
        vector(cost, n)
        assert type(queries) is list and len(queries) <= 200000
        for i, query in enumerate(queries):
            assert type(query) is list and len(query) == 2
            start, ticks = query
            assert type(start) is type(ticks) is int and 0 <= start < n
            if not 0 <= ticks <= H:
                assert i == len(queries) - 1
                return "walk limit"
    return None


def product(left, right):
    columns = list(zip(*right))
    return [[sum(a*b for a, b in zip(row, col)) for col in columns] for row in left]


def matrix_answer(data):
    state, schedule, ticks = data
    n = len(state) + 1
    identity = [[int(i == j) for j in range(n)] for i in range(n)]
    factors = [rows + [identity[-1]] for rows in schedule]
    power = identity
    for factor in factors:
        power = product(factor, power)
    turns, tail = divmod(ticks, len(factors))
    column = [[v] for v in state + [1]]
    while turns:
        if turns % 2:
            column = product(power, column)
        turns //= 2
        if turns:
            power = product(power, power)
    for factor in factors[:tail]:
        column = product(factor, column)
    assert column[-1] == [1]
    return [row[0] for row in column[:-1]]


def walk_answer(data):
    nxt, cost, requests = data
    jumps = []
    for _ in range(max((t for _, t in requests), default=0).bit_length()):
        jumps.append((nxt, cost))
        cost = [c + cost[j] for j, c in zip(nxt, cost)]
        nxt = [nxt[j] for j in nxt]
    result = []
    for pos, ticks in requests:
        elapsed = 0
        while ticks:
            bit = ticks.bit_length() - 1
            successor, fees = jumps[bit]
            elapsed += fees[pos]
            pos = successor[pos]
            ticks -= 1 << bit
        result.append([pos, elapsed])
    return result


def reference(job):
    kind, _, data = job
    if kind == "sum":
        return sum((x[1] - y[1]) * x[2] * y[2] + x[3] * y[3]
                   for x in data["tasks"] for y in data["rates"] if x[0] == y[0])
    if kind == "ranges":
        # A quadratic summand and two nested sums give degree at most four.
        diff = [sum(j*j - i*i for i in range(k) for j in range(i + 1)) for k in range(6)]
        total = 0
        for degree in range(5):
            total += diff[0] * comb(data["n"], degree)
            diff = [b - a for a, b in zip(diff, diff[1:])]
        assert diff == [0]
        return total
    if kind == "walk":
        return walk_answer(data)
    return matrix_answer(data)


def small_enough(answer):
    if type(answer) is list:
        return all(small_enough(item) for item in answer)
    return type(answer) is int and answer.bit_length() <= 300


def main():
    samples = cases()
    assert type(samples) is tuple and len(samples) == 8 and samples == cases()
    labels = set()
    errors = {}
    mixed = valid = late = 0
    sizes = set()
    endings = set()
    for item in samples:
        assert type(item) is tuple and len(item) == 3
        label, raw, expected = item
        assert type(label) is str and re.fullmatch("[a-z]{1,16}", label)
        assert label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) < 40 * 1024
        sep = b"\r\n" if b"\r" in raw else b"\n"
        endings.add((sep, raw.endswith(sep)))
        lines = raw.removesuffix(sep).split(sep)
        assert 1 <= len(lines) <= 128 and all(lines)
        jobs = [json.loads(line, object_pairs_hook=unique_object) for line in lines]
        assert lines == [compact(job) for job in jobs]
        issues = [(i, err) for i, job in enumerate(jobs) if (err := validate(job))]
        if expected is None:
            assert len(issues) == 1
            i, reason = issues[0]
            errors[label] = reason
            late += i >= 2 and i == len(lines) - 1
            continue
        assert not issues and type(expected) is bytes
        assert len(raw) + len(expected) < 40 * 1024
        answers = [reference(job) for job in jobs]
        assert small_enough(answers)
        assert expected == b"".join(compact(answer) + b"\n" for answer in answers)
        mixed += len({job[0] for job in jobs}) == 4
        sizes.add(len(lines))
        valid += 1
    assert valid == 4 and mixed >= 2 and late == 2
    assert len(endings) == 4 and 128 in sizes
    assert errors == {"latestep": "step limit", "latewalk": "walk limit",
                      "overshoot": "range limit", "shortrow": "row length"}
    print("All eight batches checked")


if __name__ == "__main__":
    main()
