"""Compare all readers against a byte-by-byte LF decoder."""

import importlib.util
from itertools import product
import sys

from workloads import cases, label, special


def reference(source, ranks):
    lines = []
    current = bytearray()
    for byte in source:
        if byte == 10:
            lines.append(bytes(current))
            current.clear()
        else:
            current.append(byte)
    lines.append(bytes(current))
    return tuple(lines[i] if i < len(lines) else None for i in ranks)


def compare(methods, job):
    expected = reference(job[1], job[3])
    saved = []
    for method in methods:
        actual = method(job)
        assert type(actual) is tuple and len(actual) == len(expected)
        assert all(type(x) is type(y) for x, y in zip(actual, expected))
        assert actual == expected, (method.__name__, job)
        saved.append(actual)
    return saved, expected


def edges(methods):
    # Matching LF count with a misplaced separator, then correct stride
    # positions with an extra LF between them.
    tricky = (b"AA\nb\ncc", b"AA\nb\n\ncc\n", b"AB\nCD\nE",
              b"\xff\0\n\rZ\n", b"   \n   \n", b"", b"x", b"\n\n")
    for source in tricky:
        compare(methods, ("line", source, None, (2, 0, 10, 1, 2, 3, 0)))
    compare(methods, ("line", b"\n", None, ()))

    # Every separator placement in a stream of up to six bytes.
    for size in range(7):
        ranks = tuple(range(size + 2))[::-1] + (0, 1, 0)
        for seq in product((10, 65), repeat=size):
            compare(methods, ("line", bytes(seq), None, ranks))


def main(path):
    spec = importlib.util.spec_from_file_location("tested_reader", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    methods = (target.direct, target.strong, target.optimized, special)
    descriptions = label()
    assert type(descriptions) is tuple and len(descriptions) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80
               for s in descriptions)
    kept = []
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert type(job) is tuple and len(job) == 4 and len(repr(job)) < 2**20
            op, source, data, ranks = job
            assert op == "line" and type(source) is bytes and data is None
            assert type(ranks) is tuple and all(type(i) is int and i >= 0 for i in ranks)
            widths = {len(line) for line in source.split(b"\n")[:-1]}
            assert (len(widths) == 1) == (name == "ordinary")
            saved, expected = compare(methods, job)
            if seed == 2:
                assert previous[name] != expected
            previous[name] = expected
            kept.append((saved, expected))
            print(seed, name, len(source), len(ranks), sum(map(len, expected)))
    edges(methods)
    for saved, expected in kept:
        assert all(values == expected for values in saved)
    print("All four methods matched in order, type and value.")


if __name__ == "__main__":
    main(sys.argv[1])
