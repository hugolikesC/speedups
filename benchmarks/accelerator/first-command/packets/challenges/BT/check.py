"""Validate the fixed fixture grammar and recompute each legal output."""

import json
from math import comb
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


class Rejected(ValueError):
    """An intentional rejection reason isolated from other assertions."""


def integer(value, low=-1000000, high=1000000):
    assert type(value) is int and low <= value <= high


def vector(values, length):
    assert type(values) is list and len(values) == length
    for value in values:
        integer(value)


def table_sum(source, tables):
    single = "sum(x[0]*x[1]+x[2]-x[3]+7 for x in lots)"
    pair = "sum(x[0]*y[0]+x[2]-y[3] for x in lots for y in bids if y[1]<=x[1])"
    assert source in (single, pair) and type(tables) is dict
    if not tables:
        assert source == single
        raise Rejected("notables")
    assert set(tables) == ({"lots"} if source == single else {"lots", "bids"})
    for rows in tables.values():
        assert type(rows) is list and len(rows) <= 16384
        for row in rows:
            if row == []:
                assert source == single and rows == [[]]
                raise Rejected("emptyrow")
            vector(row, 4)
    if source == single:
        return sum(a*b + c - d + 7 for a, b, c, d in tables["lots"])
    return sum(a*f + c - h for a, b, c, _ in tables["lots"]
               for f, g, _, h in tables["bids"] if b >= g)


def answer(line):
    if line == b"":
        raise Rejected("blankend")
    job = json.loads(line)
    # Round-tripping also rejects repeated keys or trailing whitespace here.
    assert json.dumps(job, separators=(",", ":")).encode("ascii") == line
    assert type(job) is list and len(job) == 3
    kind, source, data = job
    assert type(kind) is str and type(source) is str
    if kind == "sum":
        return table_sum(source, data)
    if kind == "ranges":
        assert source == "sum(j+1 for i in range(n) for j in range(i+1))"
        assert type(data) is dict and set(data) == {"n"}
        integer(data["n"], 0, 10**15)
        return comb(data["n"] + 2, 3)
    assert source == "" and type(data) is list and len(data) == 3
    if kind == "step":
        state, phases, ticks = data
        vector(state, 2)
        assert type(phases) is list and 1 <= len(phases) <= 16
        for matrix in phases:
            assert type(matrix) is list and len(matrix) == len(state)
            for row in matrix:
                vector(row, len(state) + 1)
        integer(ticks, 0, 3)
        for i in range(ticks):
            old = state + [1]
            state = [sum(a*b for a, b in zip(row, old)) for row in phases[i % len(phases)]]
        return state
    assert kind == "walk"
    links, costs, requests = data
    assert type(links) is list and 1 <= len(links) <= 200000
    for stop in links:
        integer(stop, 0, len(links) - 1)
    vector(costs, len(links))
    assert type(requests) is list and len(requests) <= 200000
    result = []
    for query in requests:
        assert type(query) is list and len(query) == 2
        stop, ticks = query
        integer(stop, 0, len(links) - 1)
        integer(ticks, 0, 3)
        paid = 0
        for _ in range(ticks):
            paid += costs[stop]
            stop = links[stop]
        result.append([stop, paid])
    return result


def check():
    fixtures = cases()
    assert type(fixtures) is tuple and len(fixtures) == 8 and cases() == fixtures
    labels = set()
    valid = mixed = late = 0
    for fixture in fixtures:
        assert type(fixture) is tuple and len(fixture) == 3
        label, raw, expected = fixture
        assert type(label) is str and re.fullmatch("[a-z]{1,16}", label)
        assert label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and len(raw) < 40 * 1024
        assert b"\r" not in raw.replace(b"\r\n", b"")
        lines = raw.splitlines()
        if not lines:
            assert label == "noinput" and raw == b"" and expected is None
            continue
        assert 1 <= len(lines) <= 128
        replies = []
        for index, line in enumerate(lines):
            try:
                replies.append(answer(line))
            except Rejected as error:
                assert expected is None and index == len(lines) - 1
                assert str(error) == label
                late += index >= 2
                break
        else:
            assert type(expected) is bytes
            output = "".join(json.dumps(x, separators=(",", ":")) + "\n" for x in replies)
            assert expected == output.encode("ascii"), label
            valid += 1
            mixed += {json.loads(line)[0] for line in lines} == {"sum", "ranges", "step", "walk"}
    assert (valid, mixed, late) == (4, 2, 2)
    assert {"noinput", "notables", "emptyrow", "blankend"} <= labels


if __name__ == "__main__":
    check()
