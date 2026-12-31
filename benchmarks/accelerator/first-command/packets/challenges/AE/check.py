"""Validate the fixture format and reconstruct answers from decoded requests."""

import json
from math import comb
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


class Invalid(Exception):
    pass


def _unique(items):
    result = dict(items)
    assert len(result) == len(items)
    return result


def _bounded(value, low, high, error):
    assert type(value) is int
    if not low <= value <= high:
        raise Invalid(error)


def _vector(row, width, error):
    assert type(row) is list
    if len(row) != width:
        raise Invalid(error)
    for item in row:
        _bounded(item, -1000000, 1000000, "magnitude")


def _ranges(source, data):
    assert type(data) is dict and set(data) == {"n"}
    n = data["n"]
    _bounded(n, 0, 10**15, "stop")
    # For each distance d there are n-d pairs. Count marked subsets
    # of the d intervening steps to sum d and d*(d-1) independently.
    linear = comb(n + 1, 3)
    if source == "sum(j-i for i in range(n) for j in range(i+1))":
        return -linear
    assert source == "sum((i-j)*(i-j) for i in range(n) for j in range(i+1))"
    return 2 * comb(n + 1, 4) + linear


def _tables(source, data):
    assert source == "sum(x[1]*y[1] for x in a for y in b if x[0]==y[0])"
    assert type(data) is dict and set(data) == {"a", "b"}
    for table in data.values():
        assert type(table) is list and 1 <= len(table) <= 16384
        for row in table:
            _vector(row, 4, "table")
    return sum(x[1] * y[1] for x in data["a"] for y in data["b"] if x[0] == y[0])


def _steps(data):
    state, schedule, count = data
    size = len(state)
    assert 1 <= size <= 16 and type(schedule) is list and 1 <= len(schedule) <= 16
    _vector(state, size, "state")
    for matrix in schedule:
        assert type(matrix) is list and len(matrix) == size
        for row in matrix:
            _vector(row, size + 1, "matrix")
    _bounded(count, 0, 10**15, "steps")
    assert count <= 2
    for i in range(count):
        extended = state + [1]
        state = [sum(x * y for x, y in zip(row, extended))
                 for row in schedule[i % len(schedule)]]
        assert all(abs(x).bit_length() <= 300 for x in state)
    return state


def _walk(data):
    edges, costs, queries = data
    size = len(edges)
    assert type(edges) is list and 1 <= size <= 200000
    assert type(queries) is list and len(queries) <= 200000
    _vector(costs, size, "costs")
    for v in edges:
        _bounded(v, 0, size - 1, "edge")
    answers = []
    for pair in queries:
        assert type(pair) is list and len(pair) == 2
        origin, ticks = pair
        _bounded(origin, 0, size - 1, "origin")
        _bounded(ticks, 0, 10**15, "ticks")
        # Double the number of departures represented by each jump.
        destinations, weights = edges, costs
        total = 0
        while ticks:
            if ticks & 1:
                total += weights[origin]
                origin = destinations[origin]
            weights = [weights[i] + weights[v] for i, v in enumerate(destinations)]
            destinations = [destinations[v] for v in destinations]
            ticks >>= 1
        answers.append([origin, total])
    return answers


def _answer(request):
    assert type(request) is list and len(request) == 3
    kind, source, data = request
    assert type(kind) is str and type(source) is str and source.isascii()
    if kind == "ranges":
        return _ranges(source, data)
    if kind == "sum":
        return _tables(source, data)
    assert source == "" and type(data) is list and len(data) == 3
    assert kind in ("step", "walk")
    return _steps(data) if kind == "step" else _walk(data)


def check():
    batches = cases()
    assert type(batches) is tuple and len(batches) == 8 and batches == cases()
    failures = {"badmatrix": (2, "matrix"), "badticks": (3, "ticks"),
                "overlimit": (0, "stop"), "badwidth": (0, "table")}
    valid = mixed = late = 0
    labels = set()
    formats = set()
    for batch in batches:
        assert type(batch) is tuple and len(batch) == 3
        label, raw, expected = batch
        assert type(label) is str and re.fullmatch("[a-z]{1,20}", label)
        assert label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) < 40960
        separator = b"\r\n" if b"\r" in raw else b"\n"
        lines = raw.removesuffix(separator).split(separator)
        assert 1 <= len(lines) <= 128
        output = bytearray()
        kinds = set()
        errors = []
        for index, line in enumerate(lines):
            assert line.strip() and b"\r" not in line and b"\n" not in line
            request = json.loads(line, object_pairs_hook=_unique)
            try:
                result = _answer(request)
            except Invalid as exc:
                errors.append((index, str(exc)))
            else:
                kinds.add(request[0])
                output.extend(json.dumps(result, separators=(",", ":")).encode("ascii") + b"\n")
        if label in failures:
            assert expected is None and errors == [failures[label]]
            late += errors[0][0] == len(lines) - 1 and len(lines) >= 3
        else:
            assert not errors and type(expected) is bytes and expected == bytes(output)
            valid += 1
            mixed += len(kinds) == 4
            formats.add((separator, raw.endswith(separator)))
        if label == "capacity":
            assert len(lines) == 128
    assert failures.keys() <= labels and "capacity" in labels
    assert (valid, mixed, late, len(formats)) == (4, 2, 2, 4)


if __name__ == "__main__":
    check()
