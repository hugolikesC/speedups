"""Independent structural and numerical checks, without invoking a command."""

import json
from math import comb
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


class Invalid(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Invalid(reason)


def unique(items):
    result = dict(items)
    assert len(result) == len(items)
    return result


def integer(x, low=-10**6, high=10**6):
    return type(x) is int and low <= x <= high


def vector(row, length):
    return type(row) is list and len(row) == length and all(map(integer, row))


def table_sum(source, data):
    assert type(data) is dict and 1 <= len(data) <= 8
    for name, rows in data.items():
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert type(rows) is list and len(rows) <= 16384
        for row in rows:
            require(vector(row, 4), "row width")
    if source == "sum(row[1]*row[2]+row[3] for row in parts)":
        assert set(data) == {"parts"}
        return sum(b*c+d for _, b, c, d in data["parts"])
    assert source == "sum(u[1]*v[2]+u[3]-v[3] for u in lots for v in fees if v[0]==u[0])"
    assert set(data) == {"fees", "lots"}
    total = 0
    for key, amount, _, extra in data["lots"]:
        for code, _, rate, credit in data["fees"]:
            if key == code:
                total += amount * rate + extra - credit
    return total


def ranges(source, data):
    assert type(data) is dict and set(data) == {"n"}
    n = data["n"]
    assert integer(n, 0, 10**15)
    if source == "sum(j for i in range(n) for j in range(i+1))":
        if n <= 40:
            return sum(j for i in range(n) for j in range(i+1))
        # Choose a row i and two distinct positions in that row.
        return comb(n+1, 3)
    assert source == "sum(i*i for i in range(n))" and n <= 40
    return sum(i*i for i in range(n))


def multiply(left, right):
    columns = list(zip(*right))
    product = [[sum(a*b for a, b in zip(row, col)) for col in columns] for row in left]
    assert all(v.bit_length() <= 300 for row in product for v in row)
    return product


def step(data):
    state, schedule, ticks = data
    d = len(state)
    assert 1 <= d <= 16 and vector(state, d)
    assert type(schedule) is list and 1 <= len(schedule) <= 16
    assert integer(ticks, 0, 10**15)
    period = [[int(i == j) for j in range(d+1)] for i in range(d+1)]
    actions = []
    for matrix in schedule:
        assert type(matrix) is list and len(matrix) == d
        assert all(vector(row, d+1) for row in matrix)
        action = matrix + [[0]*d + [1]]
        actions.append(action)
        period = multiply(action, period)
    result = [[v] for v in state + [1]]
    cycles, tail = divmod(ticks, len(schedule))
    while cycles:
        if cycles & 1:
            result = multiply(period, result)
        cycles //= 2
        if cycles:
            period = multiply(period, period)
    for action in actions[:tail]:
        result = multiply(action, result)
    return [row[0] for row in result[:-1]]


def walk(data):
    nxt, cost, queries = data
    n = len(nxt)
    assert 1 <= n <= 200000 and vector(cost, n)
    assert type(nxt) is list and all(integer(v, 0, n-1) for v in nxt)
    assert type(queries) is list and len(queries) <= 200000
    answers = []
    for query in queries:
        assert type(query) is list and len(query) == 2
        node, ticks = query
        assert integer(node, 0, n-1)
        require(integer(ticks, 0, 10**15), "walk ticks")
        jump, charge = nxt, cost
        total = 0
        while ticks:
            if ticks & 1:
                total += charge[node]
                node = jump[node]
            ticks //= 2
            if ticks:
                charge = [t + charge[v] for t, v in zip(charge, jump)]
                jump = [jump[v] for v in jump]
        answers.append([node, total])
    return answers


def answer(job):
    require(type(job) is list and len(job) == 3, "field count")
    kind, source, data = job
    assert type(kind) is str and type(source) is str
    require(kind in ("sum", "ranges", "step", "walk"), "unknown kind")
    if kind == "sum":
        return table_sum(source, data)
    if kind == "ranges":
        return ranges(source, data)
    assert source == "" and type(data) is list and len(data) == 3
    return step(data) if kind == "step" else walk(data)


def check():
    records = cases()
    assert type(records) is tuple and len(records) == 8 and records == cases()
    labels = set()
    failures = {}
    valid = mixed = 0
    for record in records:
        assert type(record) is tuple and len(record) == 3
        label, raw, expected = record
        assert label not in labels and label.isascii() and label.isalpha() and label.islower()
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and len(raw) < 40*1024
        normal = raw.replace(b"\r\n", b"\n")
        assert b"\r" not in normal
        lines = normal.removesuffix(b"\n").split(b"\n")
        assert 1 <= len(lines) <= 128 and all(lines)
        kinds = set()
        outputs = []
        for number, line in enumerate(lines, 1):
            job = json.loads(line, object_pairs_hook=unique)
            try:
                result = answer(job)
            except Invalid as exc:
                assert label not in failures
                failures[label] = (number, len(lines), str(exc))
            else:
                kinds.add(job[0])
                outputs.append(json.dumps(result, separators=(",", ":")).encode("ascii") + b"\n")
        if label in failures:
            assert expected is None
        else:
            assert type(expected) is bytes and expected == b"".join(outputs), label
            valid += 1
            mixed += len(kinds) == 4
    assert valid == 4 and mixed >= 2
    assert failures == {
        "latewalk": (128, 128, "walk ticks"),
        "latewidth": (8, 8, "row width"),
        "unknown": (2, 5, "unknown kind"),
        "missing": (1, 5, "field count"),
    }


if __name__ == "__main__":
    check()
    print("Checks passed.")
