"""Check the fixture encodings and evaluate their specific expressions directly."""

import json
from operator import le, lt
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def _unique(entries):
    obj = dict(entries)
    assert len(obj) == len(entries)
    return obj


def _integer(value, lo=-10**6, hi=10**6):
    assert type(value) is int and lo <= value <= hi


def _row(row, width):
    assert type(row) is list and len(row) == width
    for item in row:
        _integer(item)


def _sum(source, data):
    assert type(data) is dict and set(data) == {"a", "b"}
    for table in data.values():
        assert type(table) is list and 1 <= len(table) <= 16384
        for record in table:
            _row(record, 4)
    tests = {
        "sum(p[1]-q[1] for p in a for q in b if p[0]<q[0])": lt,
        "sum(p[1]-q[1] for p in a for q in b if p[0]<=q[0])": le,
    }
    test = tests[source]
    return sum(p[1] - q[1] for p in data["a"] for q in data["b"] if test(p[0], q[0]))


def _step(data):
    state, matrices, ticks = data
    width = len(state)
    assert 1 <= width <= 16
    _row(state, width)
    assert type(matrices) is list and 1 <= len(matrices) <= 16
    for matrix in matrices:
        assert type(matrix) is list and len(matrix) == width
        for row in matrix:
            _row(row, width + 1)
    _integer(ticks, 0, 10**15)
    assert ticks <= 3
    for t in range(ticks):
        matrix = matrices[t % len(matrices)]
        state = [row[-1] + sum(row[i] * state[i] for i in range(width)) for row in matrix]
        assert all(abs(x).bit_length() <= 300 for x in state)
    return state


def _walk(data):
    edges, costs, queries = data
    count = len(edges)
    assert type(edges) is list and 1 <= count <= 200000
    assert type(queries) is list and len(queries) <= 200000
    _row(costs, count)
    for target in edges:
        _integer(target, 0, count - 1)
    answers = []
    for query in queries:
        assert type(query) is list and len(query) == 2
        start, remaining = query
        _integer(start, 0, count - 1)
        _integer(remaining, 0, 10**15)
        # Trace each distinct departure once, then use the recorded prefix costs.
        node = start
        seen = {}
        path = []
        totals = [0]
        while node not in seen:
            seen[node] = len(path)
            path.append(node)
            totals.append(totals[-1] + costs[node])
            node = edges[node]
        first = seen[node]
        loops = 0
        if remaining >= first:
            loops, offset = divmod(remaining - first, len(path) - first)
            remaining = first + offset
        answers.append([path[remaining], totals[remaining] + loops * (totals[-1] - totals[first])])
    return answers


def _answer(job):
    assert type(job) is list and len(job) == 3
    kind, source, data = job
    assert type(kind) is str and type(source) is str and source.isascii()
    if kind == "sum":
        return _sum(source, data)
    if kind == "ranges":
        assert source == "sum(i*i-2*i for i in range(n))"
        assert type(data) is dict and set(data) == {"n"}
        _integer(data["n"], 0, 10**15)
        assert data["n"] <= 5
        return sum(i*i - 2*i for i in range(data["n"]))
    assert source == "" and type(data) is list and len(data) == 3
    assert kind in {"step", "walk"}
    return _step(data) if kind == "step" else _walk(data)


def _repair(label, lines):
    # Prove the precise fault, then validate all lines including the repaired one.
    fault = lines[2]
    if label == "trailing":
        assert fault == lines[3] + b"!"
        try:
            json.loads(fault)
        except json.JSONDecodeError as error:
            assert error.pos == len(fault) - 1
        else:
            raise AssertionError("accepted garbage")
        lines[2] = lines[3]
        return
    job = json.loads(fault, object_pairs_hook=_unique)
    if label == "unknown":
        assert job[0] == "jump"
        job[0] = "walk"
    elif label == "badedge":
        assert job[0] == "walk" and job[2][0] == [1, 2]
        assert job[2][0][1] == len(job[2][0])
        job[2][0][1] = 0
    else:
        assert label == "incomplete" and job == ["step", ""]
        replacement = json.loads(lines[3], object_pairs_hook=_unique)
        assert replacement[:2] == job
        job.append(replacement[2])
    lines[2] = json.dumps(job).encode("ascii")


def check():
    batches = cases()
    assert type(batches) is tuple and len(batches) == 8 and batches == cases()
    bad = {"unknown": 3, "badedge": 3, "incomplete": 4, "trailing": 4}
    labels = set()
    endings = set()
    mixed = valid = late = 0
    for case in batches:
        assert type(case) is tuple and len(case) == 3
        label, raw, expected = case
        assert type(label) is str and re.fullmatch("[a-z]{1,16}", label)
        assert label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) < 40 * 1024
        sep = b"\r\n" if b"\r" in raw else b"\n"
        lines = raw.removesuffix(sep).split(sep)
        assert 3 <= len(lines) <= 128 and lines[0] == lines[1]
        assert all(line.strip() and b"\n" not in line and b"\r" not in line for line in lines)
        if label in bad:
            assert expected is None and len(lines) == bad[label]
            _repair(label, lines)
            late += len(lines) == 3
        jobs = [json.loads(line, object_pairs_hook=_unique) for line in lines]
        answers = [_answer(job) for job in jobs]
        changed = next(i for i, line in enumerate(lines) if line != lines[0])
        assert jobs[changed][0] != jobs[0][0]
        if label == "lastslot":
            assert changed == 127
        if label not in bad:
            assert type(expected) is bytes and len(expected) < 40 * 1024
            encoded = [json.dumps(value, separators=(",", ":")).encode("ascii") for value in answers]
            assert expected == b"\n".join(encoded) + b"\n"
            valid += 1
            mixed += len({job[0] for job in jobs}) == 4
            endings.add((sep, raw.endswith(sep)))
    assert bad.keys() <= labels and "lastslot" in labels
    assert (valid, mixed, late, len(endings)) == (4, 2, 2, 4)


if __name__ == "__main__":
    check()
