"""Run with the reviewed trial.py path as the sole argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from competitor import competitor


def reference(payload):
    kind, data, requests = payload
    out = []
    for q in requests:
        if kind == "log":
            hits = (i for i in range(len(data) - len(q) + 1)
                    if all(c == 63 or c == data[i + j] for j, c in enumerate(q)))
            out.append(next(hits, -1))
        elif kind == "catalog":
            hits = (i for i in range(len(data[0]))
                    if all(data[k][i] >= level for k, level in q))
            out.append(next(hits, -1))
        else:
            cells = {(x, y) for y, row in enumerate(data)
                     for x, value in enumerate(row) if value == 46}
            out.append(sum(all((x + a, y + b) in cells for a, b in q)
                           for y in range(len(data)) for x in range(len(data[0]))))
    return tuple(out)


def small():
    alphabet = (0, 63, 255)
    strings = tuple(bytes(s) for n in range(4) for s in product(alphabet, repeat=n))
    for text in strings:
        yield "log", text, strings + (b"????", b"???\xff", b"\xff???")
    yield "log", bytes(range(256)), tuple(bytes((i, 63)) for i in range(256))

    for bits in product(b".#", repeat=6):
        board = (bytes(bits[:3]), bytes(bits[3:]))
        shapes = (((0, 0),), ((1, 0), (0, 1)), ((0, 1), (2, 0)),
                  ((0, 0), (0, 0)), ((0, 0), (3, 0)), ((0, 0), (0, 2)))
        yield "floor", board, shapes
    yield "floor", (b".",), ()
    yield "catalog", (b"",), ((), ((0, 0),), ((0, 255), (0, 255)))
    for seed in (1, 2):
        draw = Random(seed).random

        def pick(n):
            return int(n * draw())

        for n in (1, 15, 16, 17, 18, 99):
            columns = (bytes(n - 1) + b"\xff", bytes(pick(256) for _ in range(n)))
            tests = ((), ((0, 255), (1, 0)), ((0, 0), (0, 255)))
            queries = tuple(tuple((pick(2), pick(256)) for _ in range(pick(6)))
                            for _ in range(30))
            yield "catalog", columns, tests + queries
        for _ in range(10):
            board = tuple(bytes(46 if pick(3) else 35 for _ in range(9))
                          for _ in range(7))
            shapes = tuple(((0, pick(7)), (pick(9), 0)) +
                           tuple((pick(10), pick(8)) for _ in range(pick(6)))
                           for _ in range(10))
            yield "floor", board, shapes


def main(path):
    spec = spec_from_file_location("subject", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []

    def compare(payload):
        expected = reference(payload)
        for method in (competitor, target.direct, target.strong, target.optimized):
            got = method(payload)
            assert type(got) is tuple and all(type(x) is int for x in got)
            assert got == expected, (method.__name__, got, expected)
            saved.append((got, expected))
        return expected

    for seed in (1, 2):
        for case, payload in target.cases(seed).items():
            expected = compare(payload)
            kind, data, requests = payload
            if kind == "catalog":
                early = sum(len(q) == 2 and 0 <= i < 16
                            for q, i in zip(requests, expected))
                print(seed, case, len(requests), "pair prefix hits", early)
            elif kind == "floor":
                offsets = [p for q in requests for p in q]
                print(seed, case, "distinct/total offsets", len(set(offsets)), len(offsets))
    for payload in small():
        compare(payload)
    assert all(reply == expected for reply, expected in saved)
    print(len(saved) // 4, "jobs passed, including retained replies")


if __name__ == "__main__":
    main(sys.argv[1])
