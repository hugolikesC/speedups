"""Validate the wire format and independently compute every answer."""

import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from stress import cases
finally:
    sys.path.pop(0)


def unique(pairs):
    result = dict(pairs)
    assert len(result) == len(pairs)
    return result


def integer(value, low=-10**6, high=10**6):
    assert type(value) is int and low <= value <= high


def vector(row, length):
    assert type(row) is list and len(row) == length
    for x in row:
        integer(x)


def answer(kind, source, data):
    # Only the four exact expressions used by these fixtures are accepted.
    if kind == "sum":
        assert type(data) is dict
        for table in data.values():
            assert type(table) is list and len(table) <= 16384
            for row in table:
                vector(row, 4)
        if source == "sum(x[2]*y[3] for x in a for y in b if x[0]==y[0])":
            assert set(data) == {"a", "b"}
            return sum(x[2] * y[3] for x in data["a"] for y in data["b"] if x[0] == y[0])
        assert source == "sum(x[0]*x[1]+x[2]-x[3] for x in a)"
        assert set(data) == {"a"}
        return sum(x * y + z - w for x, y, z, w in data["a"])

    if kind == "ranges":
        assert type(data) is dict and set(data) == {"n"}
        n = data["n"]
        integer(n, 0, 127)
        if source == "sum(i for i in range(n))":
            return sum(range(n))
        assert source == "sum(j-i for i in range(n) for j in range(i+1))"
        return sum(j - i for i in range(n) for j in range(i + 1))

    assert type(data) is list and len(data) == 3
    if kind == "step":
        state, matrices, ticks = data
        d = len(state)
        assert 1 <= d <= 16
        vector(state, d)
        assert type(matrices) is list and 1 <= len(matrices) <= 16
        for matrix in matrices:
            assert type(matrix) is list and len(matrix) == d
            for row in matrix:
                vector(row, d + 1)
        integer(ticks, 0, 3)
        for tick in range(ticks):
            inputs = state + [1]
            state = [sum(x * y for x, y in zip(row, inputs))
                     for row in matrices[tick % len(matrices)]]
            assert all(x.bit_length() <= 300 for x in state)
        return state

    assert kind == "walk"
    links, costs, queries = data
    size = len(links)
    assert type(links) is list and 1 <= size <= 200000
    for link in links:
        integer(link, 0, size - 1)
    vector(costs, size)
    assert type(queries) is list and len(queries) <= 200000
    output = []
    for query in queries:
        assert type(query) is list and len(query) == 2
        pos, ticks = query
        integer(pos, 0, size - 1)
        integer(ticks, 0, 10**15)
        if links[pos] == pos:
            total = ticks * costs[pos]
        else:
            assert ticks <= 4
            total = 0
            for _ in range(ticks):
                total += costs[pos]
                pos = links[pos]
        output.append([pos, total])
    return output


def inspect(raw, crlf, terminated):
    assert type(raw) is bytes and 0 < len(raw) < 40 * 1024
    assert raw.endswith(b"\n") == terminated
    end = b"\r\n" if crlf else b"\n"
    lines = raw.removesuffix(end).split(end)
    issues, kinds, replies = [], set(), []
    decoder = json.JSONDecoder(object_pairs_hook=unique)
    for number, line in enumerate(lines, 1):
        assert all(32 <= c <= 126 for c in line)
        if number > 128:
            issues.append((number, "count"))
        text = line.decode("ascii").strip(" ")
        if not text:
            assert line
            issues.append((number, "blank"))
            continue
        job, used = decoder.raw_decode(text)
        if used != len(text):
            assert text[used:].strip(" ") == "[]"
            issues.append((number, "extra"))
        assert type(job) is list and len(job) == 3
        kind, source, data = job
        assert type(kind) is str and type(source) is str and source.isascii()
        if kind in ("step", "walk") and source:
            assert source == " "
            issues.append((number, "source"))
        kinds.add(kind)
        value = answer(kind, source, data)
        replies.append(json.dumps(value, separators=(",", ":")) + "\n")
    return len(lines), issues, kinds, "".join(replies).encode("ascii")


def main():
    fixtures = cases()
    assert type(fixtures) is tuple and len(fixtures) == 8 and fixtures == cases()
    sizes = {"padded": 4, "tail": 4, "limit": 128, "wide": 1,
             "blank": 3, "quoted": 2, "suffix": 3, "overflow": 129}
    errors = {"blank": (2, "blank"), "quoted": (1, "source"),
              "suffix": (3, "extra"), "overflow": (129, "count")}
    seen = set()
    mixed = late = 0
    for fixture in fixtures:
        assert type(fixture) is tuple and len(fixture) == 3
        label, raw, expected = fixture
        assert type(label) is str and re.fullmatch("[a-z]{1,16}", label)
        assert label not in seen
        seen.add(label)
        crlf = label in {"padded", "tail", "blank", "suffix", "overflow"}
        terminated = label not in {"tail", "wide", "suffix"}
        count, problems, kinds, stdout = inspect(raw, crlf, terminated)
        assert count == sizes[label]
        if label in errors:
            assert expected is None and problems == [errors[label]], label
            late += count >= 3 and problems[0][0] == count
        else:
            assert not problems and type(expected) is bytes and expected == stdout, label
            mixed += kinds == {"sum", "ranges", "step", "walk"}
    assert seen == set(sizes) and mixed == late == 2
    print("OK  4 valid batches, 4 invalid batches, 2 mixed, 2 late failures")


if __name__ == "__main__":
    main()
