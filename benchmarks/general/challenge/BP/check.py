"""Run with the reviewed trial.py file as the only command-line argument."""

import importlib.util
from random import Random
import sys

from competitor import competitor


def reference(payload):
    kind, path, tables, data, query = payload
    for table in path:
        data = bytes(table[x] for x in data)
        query = bytes(table[x] for x in query)
    out = []
    for table in tables:
        if kind == "cover":
            answer = bytes(sorted({table[x] for x in data}))
        else:
            answer = bytes(table[x] for x in data)
            if kind == "search":
                answer = answer.find(bytes(table[x] for x in query))
        out.append(answer)
    return tuple(out)


def validate(value, kind, expected):
    assert type(value) is tuple and len(value) == len(expected)
    cls = int if kind == "search" else bytes
    assert all(type(item) is cls for item in value)
    assert value == expected


def stress(seed):
    draw = Random(seed).random

    def buf(n, width=256):
        return bytes(int(draw() * width) for _ in range(n))

    identity = bytes(range(256))
    reverse = identity[::-1]
    collapse = bytes(256)
    alias = bytes.maketrans(b"_", b"-")
    collide = bytes.maketrans(b"Q", b"W")
    tables = identity, alias, reverse, alias
    for size in (0, 1, 255, 256, 257, 511, 512, 513, 1024, 1025, 2049):
        data = buf(size, 8) + (b"\xfe" if size > 64 else b"")
        for path in ((), (reverse,), (reverse, buf(256, 32), alias)):
            maps = tables + (buf(256), collapse)
            yield "render", path, maps, data, b""
            yield "cover", path, maps, data, b""
            yield "search", path, maps, data, buf(7, 8)
    # The last code can be absent from the entire sampled prefix.
    data = b"a" * 1500 + b"\xff"
    change = bytes.maketrans(b"\xff", b"x")
    yield "render", (), (identity, change, identity), data, b""
    yield "cover", (), tables, data, b""
    # Unused interior codes in a conservative range must never enter coverage.
    yield "cover", (), (identity, reverse), b"\0\xff" * 900, b""
    yield "cover", (collapse,), (identity,), data, b""
    for query in (b"", b"Q", b"W-X", b"W-XX", b"x" * 129, b"x" * 2400):
        for prefix in (b"", b"W_X", b"W__W_X", b"W_X" * 8, b"W_X" * 9):
            data = b"Q-X" + prefix + b"x" * 1100 + b"W-X"
            yield "search", (), tables, data, query
            yield "search", (), tables + (collide,), data, query
    yield "search", (), tables, b"x" * 600 + b"W", b"W"
    yield "search", (), tables, b"W" * 900, b"W-X"
    yield "search", (), tables, b"w" * 900, b"Wx"
    yield "search", (), tables, b"A" * 1100, b"B"
    yield "search", (), (identity, bytes.maketrans(b"B", b"A"), identity), b"A" * 1100, b"B"
    yield "search", (), (identity,), b"ab" * 700, b"b"
    path = (reverse, identity) * 32
    maps = tuple(buf(256) for _ in range(63)) + (identity,)
    for kind in ("render", "search", "cover"):
        yield kind, path, maps, buf(1100), b"test" if kind == "search" else b""


def main():
    spec = importlib.util.spec_from_file_location("reviewed_trial", sys.argv[1])
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []
    count = 0
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for payload in jobs.values():
            expected = reference(payload)
            for function in (trial.direct, trial.strong, trial.optimized, competitor):
                value = function(payload)
                validate(value, payload[0], expected)
            saved.append((value, payload[0], expected))
        for payload in stress(seed):
            expected = reference(payload)
            validate(competitor(payload), payload[0], expected)
            validate(trial.optimized(payload), payload[0], expected)
            count += 1
    for result, kind, expected in saved:
        validate(result, kind, expected)
    print("Passed", len(saved), "generated jobs and", count, "additional jobs.")


if __name__ == "__main__":
    main()
