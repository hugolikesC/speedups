"""Run with the path of the reviewed trial.py as the sole argument."""

import importlib.util
from itertools import product
from struct import pack
import sys

from competitor import competitor


def reference(kind, page):
    if kind == "time":
        minutes = (page[i] + 256 * page[i + 1] for i in range(0, len(page), 2))
        return "".join(f"{m // 60:02}:{m % 60:02}" for m in minutes).encode("ascii")
    triples = zip(page[::3], page[1::3], page[2::3])
    if kind == "stock":
        return bytes(max(0, c - a - b) for a, b, c in triples)
    return bytes((77 * a + 150 * b + 29 * c + 128) // 256 for a, b, c in triples)


def verify(job, methods):
    kind, pages = job
    expected = tuple(reference(kind, page) for page in pages)
    for method in methods:
        output = method(job)
        assert type(output) is tuple and all(type(row) is bytes for row in output)
        assert output == expected, (kind, method.__name__)
    return output, expected


def extra():
    times = b"".join(pack("<H", t) for t in range(1440))
    boundary = pack("<6H", 1439, 0, 60, 59, 1379, 1380)
    verify(("time", (b"", times, times, boundary, boundary + b"\0\0",
                     b"", times * 3)), (competitor,))
    values = (0, 1, 2, 31, 63, 64, 127, 128, 129, 191, 254, 255)
    triples = b"".join(bytes(p) for p in product(values, repeat=3))
    for kind in ("rgb", "stock"):
        verify((kind, (b"", triples, triples, triples + b"\0\0\0",
                       triples[::-1], b"", triples * 2)), (competitor,))
    for kind in ("rgb", "stock", "time"):
        verify((kind, ()), (competitor,))

    # All 511 two-input sums against every possible target, in small batches.
    for start in range(0, 511, 16):
        page = bytearray()
        for s in range(start, min(start + 16, 511)):
            a = min(s, 255)
            for c in range(256):
                page.extend((a, s - a, c))
        verify(("stock", (bytes(page),)), (competitor,))


def main(path):
    spec = importlib.util.spec_from_file_location("review_target", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    methods = (target.direct, target.strong, target.optimized, competitor)
    saved = []
    for seed in (1, 2):
        for name, job in target.cases(seed).items():
            output, expected = verify(job, methods)
            saved.append((job, output, expected))
            print(seed, name, len(output), sum(map(len, output)))
    extra()
    for job, output, expected in reversed(saved):
        assert output == expected == competitor(job)
    print("All full ordered answers, types and retained replies passed.")


if __name__ == "__main__":
    main(sys.argv[1])
