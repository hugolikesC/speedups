"""Run with the path to the reviewed trial.py as the first argument."""

import importlib.util
import sys

from workloads import cases, label, special


def load(path):
    spec = importlib.util.spec_from_file_location("byte_trial", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(job):
    kind, path, profiles, data, query = job
    for table in path:
        data = bytes(table[b] for b in data)
        query = bytes(table[b] for b in query)
    if kind == "cover":
        used = set(data)
        return tuple(bytes(sorted({table[b] for b in used})) for table in profiles)
    mapped = tuple(bytes(table[b] for b in data) for table in profiles)
    if kind == "render":
        return mapped
    return tuple(buf.find(bytes(t[b] for b in query))
                 for buf, t in zip(mapped, profiles))


def compare(module, job):
    assert type(job) is tuple and len(job) == 5
    kind, path, profiles, data, query = job
    assert type(kind) is str and kind in ("cover", "render", "search")
    assert type(path) is type(profiles) is tuple
    assert len(path) <= 64 and 1 <= len(profiles) <= 64
    assert all(type(t) is bytes and len(t) == 256 for t in path + profiles)
    assert type(data) is type(query) is bytes
    assert kind == "search" or not query
    assert len(repr(job)) < (1 << 20)
    expected = reference(job)
    answer_type = int if kind == "search" else bytes
    for fn in (module.direct, module.strong, module.optimized, special):
        result = fn(job)
        assert type(result) is tuple and all(type(x) is answer_type for x in result)
        assert result == expected, (fn.__name__, kind, len(data))
    return result, expected


def edges():
    codes = bytes(range(256))
    invert = codes[::-1]
    low = bytes(x % 16 for x in codes)
    zero = bytes(256)
    profiles = (invert, low, zero, invert)
    yield "cover", (), profiles, b"", b""
    yield "cover", (zero,), profiles, b"\xff\x00", b""
    yield "cover", (), (codes,), codes * 5, b""
    yield "cover", (low, invert) * 32, profiles * 16, codes * 2, b""
    for n in (255, 256, 257, 511, 512, 513, 1024):
        yield "cover", (invert, low), profiles, b"\x00" * (n - 1) + b"\xff", b""
    yield "render", (invert, low), profiles, b"\xff\x00\xfe" * 200, b""
    yield "search", (low, invert), profiles, codes, b""
    yield "search", (), (codes, zero, codes), b"\x01" * 800, b"\x02"
    yield "search", (invert,), profiles, b"", b"\x01"


def main(path):
    module = load(path)
    labels = label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    first = cases(1)
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert (job == first[name]) == (seed == 1)
            kind, path, profiles, data, _ = job
            assert kind == "cover" and len(data) % 40 == 0
            result, expected = compare(module, job)
            saved.append((result, expected))
            for table in path:
                data = data.translate(table)
            print(seed, name, len(data), "cells,", len(set(data)), "input glyphs,",
                  len(set(result)), "distinct inventories across", len(profiles), "profiles")
    additional = list(edges())
    for job in additional:
        compare(module, job)
    assert all(actual == expected for actual, expected in saved)
    print("Passed", len(saved), "generated jobs and", len(additional), "edge cases")


if __name__ == "__main__":
    main(sys.argv[1])
