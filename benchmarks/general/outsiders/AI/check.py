"""Run with the reviewed trial.py path as the first argument."""

import importlib.util
from itertools import groupby
import sys

from workloads import cases, label, special


def reference(data):
    pairs = []
    for value, group in groupby(data):
        full, tail = divmod(sum(1 for _ in group), 255)
        pairs.extend((255, value) * full)
        if tail:
            pairs.extend((tail, value))
    return bytes(pairs)


def verify(job, methods):
    tag, streams = job
    assert type(job) is tuple and type(tag) is str and tag == "pack"
    assert type(streams) is tuple and all(type(d) is bytes for d in streams)
    expected = tuple(reference(d) for d in streams)
    assert max(len(repr(job)), len(repr(expected))) < 2**20
    saved = []
    for method in methods:
        result = method(job)
        assert type(result) is tuple and all(type(r) is bytes for r in result)
        assert result == expected, (method.__name__, job, result, expected)
        saved.append((result, expected))
    return saved


def edges():
    yield ()
    yield (b"",)
    yield (b"\x00" * 256,) * 3
    yield tuple(bytes((v,)) * n for v in (0, 1, 255)
                for n in (0, 1, 23, 24, 25, 63, 64, 65, 254, 255, 256, 510, 511))
    yield (b"\x00" * 80 + b"\x02" + b"\x00" * 80, bytes(range(256)),
           b"\x01" * 64 + b"\x00\x01" * 110, b"", b"\xff")
    tail = b"\x01" * 254 + b"\x00" * 56
    yield (tail, b"\x01" + tail, b"\x00" + tail, b"\x01" * 7 + tail, tail)
    yield tuple(b"\x00" * 64 + bytes((v,)) + b"\x00" * 510 for v in (1, 2, 0, 3))
    yield (b"\x01\x00" * 32, b"\x00\x01" * 3 + b"\x00" * 300,
           b"\x00\x01" * 4 + b"\x00" * 300)


def main(path):
    spec = importlib.util.spec_from_file_location("reviewed", path)
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)
    methods = (trial.direct, trial.strong, trial.optimized, special)
    labels = label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert cases(seed) == jobs
        for name, job in jobs.items():
            if previous is not None:
                assert job != previous[name]
            size = 1440 if name == "ordinary" else 900
            assert len(job[1]) == 6
            assert all(len(d) == size and set(d) == {0, 1} for d in job[1])
            replies = verify(job, methods)
            saved.extend(replies)
            print(seed, name, "input", 6 * size, "encoded", sum(map(len, replies[0][0])))
        previous = jobs
    for i, streams in enumerate(edges(), 1):
        saved.extend(verify(("pack", streams), methods))
    assert all(got == expected for got, expected in saved)
    print("OK: four generated jobs,", i, "edge batches and retained answers")


if __name__ == "__main__":
    main(sys.argv[1])
