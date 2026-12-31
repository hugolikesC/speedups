"""Independent checks of framing, request shapes, results and batch rejection."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def require(ok):
    if not ok:
        raise ValueError("invalid request")


def integer(x, low=-10**6, high=10**6):
    require(type(x) is int and low <= x <= high)


def array(x, low, high):
    require(type(x) is list and low <= len(x) <= high)


def route(data):
    array(data, 3, 3)
    nxt, cost, queries = data
    array(nxt, 1, 200000)
    n = len(nxt)
    array(cost, n, n)
    array(queries, 0, 200000)
    for dest in nxt:
        integer(dest, 0, n-1)
    for value in cost:
        integer(value)
    for query in queries:
        array(query, 2, 2)
        integer(query[0], 0, n-1)
        integer(query[1], 0, 10**15)

    # Each layer stores the destination and charge for twice as many hops.
    layers = [tuple(zip(nxt, cost))]
    width = max((count for _, count in queries), default=0).bit_length()
    for _ in range(1, width):
        last = layers[-1]
        layers.append(tuple((last[j][0], price + last[j][1]) for j, price in last))
    replies = []
    for at, count in queries:
        total = 0
        for bit, layer in enumerate(layers):
            if count & (1 << bit):
                at, extra = layer[at]
                total += extra
        replies.append((at, total))
    return replies


def schedule(data):
    array(data, 3, 3)
    opening, matrices, ticks = data
    array(opening, 1, 16)
    d = len(opening)
    array(matrices, 1, 16)
    integer(ticks, 0, 10**15)
    for value in opening:
        integer(value)
    for matrix in matrices:
        array(matrix, d, d)
        for row in matrix:
            array(row, d+1, d+1)
            for value in row:
                integer(value)
    # Both schedules here recur in two steps. Include the phase in the key.
    state = tuple(opening)
    seen, states = {}, []
    for i in range(8):
        slot = i % len(matrices)
        if i == ticks:
            return state
        key = (slot, state)
        if key in seen:
            first = seen[key]
            return states[first + (ticks - first) % (i - first)]
        seen[key] = i
        states.append(state)
        state = tuple(sum(x*y for x, y in zip(row, state + (1,))) for row in matrices[slot])
        assert all(v.bit_length() <= 300 for v in state)
    raise AssertionError("unexpected schedule")


def answer(job):
    array(job, 3, 3)
    kind, source, data = job
    require(type(kind) is str and type(source) is str)
    if kind in ("walk", "step"):
        require(source == "")
        return route(data) if kind == "walk" else schedule(data)
    require(type(data) is dict)
    if kind == "ranges":
        require(set(data) == {"n"})
        n = data["n"]
        integer(n, 0, 10**15)
        if source == "sum(i for i in range(n))":
            pairs, middle = divmod(n, 2)
            return pairs * (n - 1) + middle * pairs
        require(source == "sum(i - 2*j for i in range(n) for j in range(i+1))")
        assert n <= 10
        return sum(i - 2*j for i in range(n) for j in range(i + 1))
    require(kind == "sum")
    for table in data.values():
        array(table, 0, 16384)
        for row in table:
            array(row, 4, 4)
            for value in row:
                integer(value)
    if source == "sum(z[0] - z[1] for z in stops)":
        require(set(data) == {"stops"})
        return sum(row[0] - row[1] for row in data["stops"])
    require(source == "sum(item[1] * route[2] for item in loads for route in fees if route[0] == item[0])")
    require(set(data) == {"loads", "fees"})
    return sum(a[1] * b[2] for a in data["loads"] for b in data["fees"] if a[0] == b[0])


def unique(pairs):
    assert len(dict(pairs)) == len(pairs)
    return dict(pairs)


def main():
    entries = cases()
    assert type(entries) is tuple and len(entries) == 8 and entries == cases()
    labels = set()
    valid = invalid = mixed = late = 0
    for entry in entries:
        assert type(entry) is tuple and len(entry) == 3
        label, raw, expected = entry
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) < 40 * 1024
        assert b"\r" not in raw.replace(b"\r\n", b"")
        lines = raw.splitlines()
        assert lines and all(line.strip() for line in lines)
        replies, bad, kinds = [], [], set()
        for index, line in enumerate(lines):
            job = json.loads(line, object_pairs_hook=unique)
            try:
                value = answer(job)
                require(index < 128)
            except ValueError:
                bad.append(index)
            else:
                kinds.add(job[0])
                replies.append(json.dumps(value, separators=(",", ":")).encode("ascii") + b"\n")
        if expected is None:
            assert bad == [len(lines) - 1], label
            invalid += 1
            late += int(len(replies) >= 2)
        else:
            assert type(expected) is bytes and not bad
            assert b"".join(replies) == expected, label
            valid += 1
            mixed += int(kinds == {"sum", "ranges", "step", "walk"})
    assert valid == invalid == 4 and mixed >= 2 and late >= 2
    print("All batch fixtures verified.")


if __name__ == "__main__":
    main()
