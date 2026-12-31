"""Check the byte fixtures independently without calling a command."""

import ast
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


class Rejected(ValueError):
    pass


def unique(pairs):
    obj = dict(pairs)
    assert len(obj) == len(pairs)
    return obj


def vector(values, length):
    assert type(values) is list and len(values) == length
    assert all(type(v) is int and abs(v) <= 10**6 for v in values)


def syntax(text):
    # Compare syntax data only. No expression is run.
    assert text.isascii() and text.isprintable()
    return ast.dump(ast.parse(text))


def total(kind, text, data):
    tree = syntax(text)
    assert type(data) is dict
    if kind == "sum":
        for rows in data.values():
            assert type(rows) is list and len(rows) <= 16384
            for row in rows:
                vector(row, 4)
        if set(data) == {"bins"}:
            assert tree == syntax("sum(row[0]*(row[1]-row[2]) for row in bins)")
            return sum(q * price - q * rebate for q, price, rebate, _ in data["bins"])
        assert set(data) == {"plans", "rates"}
        assert tree == syntax("sum(p[1]*(q[2]-p[3]) for p in plans for q in rates if q[0]==p[0])")
        amount = 0
        for code, _, charge, _ in data["rates"]:
            for route, trips, _, baseline in data["plans"]:
                if code == route:
                    amount += trips * charge - trips * baseline
        return amount

    assert set(data) == {"n"}
    n = data["n"]
    assert type(n) is int and 0 <= n <= 10**15
    if tree == syntax("sum(i for i in range(n))"):
        return n * (n - 1) // 2
    assert n <= 10
    if tree == syntax("sum(2*i-j for i in range(n) for j in range(i+1))"):
        return sum(3 * i * (i + 1) // 2 for i in range(n))
    if tree == syntax("sum(j for i in range(n) for j in range(i+1))"):
        return sum(i * (i + 1) // 2 for i in range(n))
    assert tree == syntax("sum(k-i+j for i in range(n) for j in range(i) for k in range(i+j+1))")
    value = 0
    for i in range(n):
        for j in range(i):
            width = i + j + 1
            value += width * (j - i) + width * (width - 1) // 2
    return value


def step(state, schedule, ticks):
    size = len(state)
    assert 1 <= size <= 16
    vector(state, size)
    assert type(schedule) is list and 1 <= len(schedule) <= 16
    for matrix in schedule:
        assert type(matrix) is list and len(matrix) == size
        for row in matrix:
            vector(row, size + 1)
    assert type(ticks) is int
    if ticks < 0:
        raise Rejected("negative")
    assert ticks <= 10**15
    if ticks > 10:
        assert size == 1 and len(schedule) == 1 and schedule[0][0][0] == 1
        return [state[0] + ticks * schedule[0][0][1]]
    for index in range(ticks):
        state = [row[-1] + sum(a * b for a, b in zip(row, state))
                 for row in schedule[index % len(schedule)]]
    return state


def walk(nxt, costs, queries):
    size = len(nxt)
    assert 1 <= size <= 200000
    assert type(nxt) is list and all(type(v) is int and 0 <= v < size for v in nxt)
    vector(costs, size)
    assert type(queries) is list and len(queries) <= 200000
    rows = []
    for query in queries:
        assert type(query) is list and len(query) == 2
        pos, length = query
        assert type(pos) is int and 0 <= pos < size
        assert type(length) is int and 0 <= length <= 10**15
        if size == 1:
            rows.append([0, length * costs[0]])
            continue
        assert length <= 10
        elapsed = 0
        for _ in range(length):
            elapsed += costs[pos]
            pos = nxt[pos]
        rows.append([pos, elapsed])
    return rows


def answer(job):
    assert type(job) is list and len(job) == 3
    kind, source, data = job
    assert type(kind) is str and kind in ("sum", "ranges", "step", "walk")
    assert type(source) is str
    if kind in ("sum", "ranges"):
        return total(kind, source, data)
    assert type(data) is list and len(data) == 3
    result = step(*data) if kind == "step" else walk(*data)
    if source != "":
        raise Rejected("blank")
    return result


def check():
    fixtures = cases()
    assert type(fixtures) is tuple and len(fixtures) == 8 and fixtures == cases()
    labels = set()
    valid = mixed = late = 0
    for fixture in fixtures:
        assert type(fixture) is tuple and len(fixture) == 3
        label, raw, expected = fixture
        assert type(label) is str and label.isascii() and label.islower()
        assert label.isidentifier() and len(label) <= 16 and label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) < 40 * 1024
        stream = raw.replace(b"\r\n", b"\n")
        assert b"\r" not in stream
        lines = stream.removesuffix(b"\n").split(b"\n")
        assert 1 <= len(lines) <= 128 and all(line.strip() for line in lines)
        errors, output, kinds = [], [], set()
        for index, line in enumerate(lines):
            try:
                job = json.loads(line, object_pairs_hook=unique)
                value = answer(job)
            except json.JSONDecodeError:
                errors.append((index, "json"))
            except Rejected as exc:
                errors.append((index, str(exc)))
            else:
                kinds.add(job[0])
                output.append(json.dumps(value, separators=(",", ":")).encode("ascii") + b"\n")
        if expected is None:
            reason = {"broken": "json", "extra": "json", "blank": "blank", "negative": "negative"}
            assert errors == [(len(lines) - 1, reason[label])]
            late += len(lines) >= 3
        else:
            assert type(expected) is bytes and not errors
            assert expected == b"".join(output), label
            valid += 1
            mixed += len(kinds) == 4
    assert valid == 4 and mixed == 2 and late == 2


if __name__ == "__main__":
    check()
