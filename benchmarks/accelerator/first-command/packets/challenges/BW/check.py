"""Independent checks for the exact schemas used in these fixtures."""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


LIMIT = 10**15


class Rejection(ValueError):
    """A deliberate protocol error in an otherwise checked fixture."""


def unique_map(pairs):
    obj = dict(pairs)
    assert len(obj) == len(pairs)
    return obj


def integer(x, low=-1000000, high=1000000):
    assert type(x) is int and low <= x <= high


def invoice(source, data):
    signs = {
        "sum(a[1]*b[1]+a[2] for a in orders for b in rates if b[0]==a[0])": 1,
        "sum(a[1]*b[1]-a[2] for a in orders for b in rates if b[0]==a[0])": -1,
    }
    sign = signs[source]
    assert type(data) is dict and set(data) == {"orders", "rates"}
    for table in data.values():
        assert type(table) is list and len(table) <= 16384
        for row in table:
            assert type(row) is list
            if len(row) != 4:
                raise Rejection("row width")
            for field in row:
                integer(field)
    return sum(a[1] * b[1] + sign * a[2] for a in data["orders"]
               for b in data["rates"] if b[0] == a[0])


def triangle(source, data):
    assert source == "sum(j-i for i in range(n) for j in range(i+1))"
    assert type(data) is dict and set(data) == {"n"}
    n = data["n"]
    integer(n, 0, LIMIT)
    if n <= 20:
        return sum(j - i for i in range(n) for j in range(i + 1))
    # Summing by fixed j gives j*(n-j) from positive terms, while
    # each i contributes i*(i+1) to the subtracted terms.
    linear = n * (n - 1) // 2
    squares = n * (n - 1) * (2 * n - 1) // 6
    return (n * linear - squares) - (squares + linear)


def product(left, right):
    return [[sum(a * b for a, b in zip(row, col)) for col in zip(*right)]
            for row in left]


def update(data):
    state, schedule, ticks = data
    assert type(state) is list and len(state) == 2
    assert type(schedule) is list and len(schedule) == 2
    integer(ticks, 0, LIMIT)
    for x in state:
        integer(x)
    for matrix in schedule:
        assert type(matrix) is list
        if len(matrix) != len(state):
            raise Rejection("matrix height")
        for row in matrix:
            assert type(row) is list and len(row) == len(state) + 1
            for x in row:
                integer(x)

    # Compute powers in homogeneous coordinates without assuming that
    # the pair of matrices is a translation.
    first, second = [m + [[0, 0, 1]] for m in schedule]
    column = [[x] for x in state + [1]]
    power = product(second, first)
    pairs = ticks // 2
    while pairs:
        if pairs & 1:
            column = product(power, column)
        power = product(power, power)
        pairs >>= 1
    if ticks % 2:
        column = product(first, column)
    assert column[-1] == [1] and all(x.bit_length() <= 300 for x, in column)
    return [x for x, in column[:-1]]


def travel(data):
    nxt, costs, queries = data
    assert all(type(v) is list for v in data)
    size = len(nxt)
    assert 1 <= size <= 200000 and len(costs) == size and len(queries) <= 200000
    for x in nxt:
        integer(x, 0, size - 1)
    for x in costs:
        integer(x)
    # Construct powers of the transition for arbitrary directed routes.
    jumps = [list(zip(nxt, costs))]
    answers = []
    for request in queries:
        assert type(request) is list and len(request) == 2
        start, ticks = request
        integer(start, 0, size - 1)
        if type(ticks) is int and ticks < 0:
            raise Rejection("negative tick")
        integer(ticks, 0, LIMIT)
        total = bit = 0
        while ticks:
            if bit == len(jumps):
                last = jumps[-1]
                jumps.append([(last[x][0], paid + last[x][1]) for x, paid in last])
            if ticks & 1:
                start, charge = jumps[bit][start]
                total += charge
            bit += 1
            ticks >>= 1
        answers.append([start, total])
    return answers


def answer(job):
    assert type(job) is list and len(job) == 3
    kind, source, data = job
    assert type(kind) is type(source) is str and source.isascii()
    if kind == "sum":
        return invoice(source, data)
    if kind == "ranges":
        return triangle(source, data)
    assert kind in ("step", "walk") and source == ""
    assert type(data) is list and len(data) == 3
    return update(data) if kind == "step" else travel(data)


def main():
    fixtures = cases()
    assert type(fixtures) is tuple and len(fixtures) == 8 and fixtures == cases()
    errors = {
        "latequery": (128, "negative tick"),
        "shortrow": (9, "row width"),
        "badmatrix": (3, "matrix height"),
        "overfull": (129, "batch size"),
    }
    labels = set()
    valid = mixed = late = 0
    endings = set()
    for fixture in fixtures:
        assert type(fixture) is tuple and len(fixture) == 3
        label, raw, expected = fixture
        assert type(label) is str and re.fullmatch("[a-z]{1,16}", label)
        assert label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) < 40960
        sep = b"\r\n" if b"\r" in raw else b"\n"
        lines = raw.removesuffix(sep).split(sep)
        assert all(line and b"\r" not in line and b"\n" not in line for line in lines)
        failures = []
        replies = []
        kinds = set()
        for number, line in enumerate(lines, 1):
            job = json.loads(line, object_pairs_hook=unique_map)
            try:
                value = answer(job)
            except Rejection as exc:
                failures.append((number, str(exc)))
            else:
                replies.append(json.dumps(value, separators=(",", ":")).encode("ascii") + b"\n")
                kinds.add(job[0])
        if len(lines) > 128:
            failures.append((len(lines), "batch size"))
        if expected is None:
            assert failures == [errors[label]], (label, failures)
            if failures[0][0] == len(lines) and 3 <= len(lines) <= 128:
                late += 1
        else:
            assert type(expected) is bytes and not failures and label not in errors
            assert expected == b"".join(replies), label
            assert len(set(lines)) < len(lines)
            valid += 1
            mixed += len(kinds) == 4
            endings.add((sep, raw.endswith(sep)))
    assert valid == 4 and mixed >= 2 and late >= 2 and len(endings) == 4
    print("Verified eight batches, ordered output bytes and intended failures")


if __name__ == "__main__":
    main()
