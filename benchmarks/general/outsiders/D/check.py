"""Run this check with the path of the reviewed trial.py as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

from workloads import cases, label, special


def reference(payload):
    tag, image, jobs = payload
    assert tag == "rejects" and type(image) is bytes and type(jobs) is tuple
    out = []
    for job in jobs:
        assert type(job) is tuple
        if len(job) == 5:
            changes, lo, hi = (job[:3],), job[3], job[4]
        else:
            changes, lo, hi = job
        assert type(changes) is tuple
        for change in changes:
            a, b, patch = change
            assert type(change) is tuple and type(patch) is bytes
            assert type(a) is type(b) is int and 0 <= a <= b <= len(image)
            image = image[:a] + patch + image[b:]
        assert type(lo) is type(hi) is int and 0 <= lo <= hi <= len(image)
        out.append(sum(pixel != 0 for pixel in image[lo:hi]))
    return tuple(out)


def verify(target, payload):
    expected = reference(payload)
    for run in (special, target.direct, target.strong, target.optimized):
        actual = run(payload)
        assert type(actual) is tuple and all(type(v) is int for v in actual)
        assert actual == expected, (run.__name__, expected, actual, payload)
    return expected


def generated(target):
    descriptions = label()
    assert type(descriptions) is tuple and len(set(descriptions)) == len(descriptions) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in descriptions)
    previous = {}
    for seed in (1, 2):
        items = cases(seed)
        assert type(items) is dict and tuple(items) == ("ordinary", "adverse")
        assert items == cases(seed)
        for name, job in items.items():
            assert type(job) is tuple and len(repr(job)) < 1 << 20
            expected = verify(target, job)
            assert len(repr(expected)) < 1 << 20
            if name in previous:
                assert job != previous[name][0] and expected != previous[name][1]
            previous[name] = job, expected
            tag, image, jobs = job
            assert all(a % 128 == b % 128 == 0 for _, a, b in jobs)
            assert special((tag, image, jobs[:4])) == expected[:4]
            edits = sum(len(batch) for batch, _, _ in jobs)
            volume = sum(b-a for _, a, b in jobs)
            print(seed, name, len(jobs), "reports,", edits, "edits,",
                  volume, "selected bytes,", len(repr(job)), "repr characters")


def boundaries(target):
    for initial, jobs in (
        (b"", ()),
        (b"", (((), 0, 0), (((0, 0, b"\0x"),), 0, 2),
               (((0, 2, b""),), 0, 0))),
        (b"ab\0c", ((0, 0, b"", 0, 4), (1, 2, b"\0\0", 1, 4),
                     (0, 5, b"x", 0, 1), (1, 1, b"\x04", 1, 2))),
        (b"\0a" * 64, (((), 12, 116),
                         (((2, 9, b"x"), (3, 8, b"000\0")), 5, 110),
                         (((4, 6, b"x"), (108, 114, b"\0")), 3, 111),
                         (((10, 10, b"xyz"), (10, 13, b""), (10, 10, b"\0")), 11, 100),
                         (((11, 100, b""),), 12, 12))),
    ):
        verify(target, ("rejects", initial, jobs))

    # Cut around page boundaries and revise an inserted run before reading.
    image = bytes(range(256)) * 33
    edits = (((4095, 4097, b"\0"*4097), (4096, 4098, b"x")), 1, 12000)
    erase = (((4095, 8191, b""), (4095, 4095, b"abc")), 0, 8192)
    scan = ((), 10, 8200)
    verify(target, ("rejects", image, (scan, edits, erase, scan, scan)))


def finite(target):
    ranges = [(a, b) for b in range(4) for a in range(b+1)]
    count = 0
    for start, end in ranges:
        for a, b in ranges:
            for patch in (b"", b"\0", b"\x01", b"\0z"):
                n = 3 + len(patch) - (b-a)
                for hi in range(n+1):
                    for lo in range(hi+1):
                        jobs = (((), start, end), (((a, b, patch),), lo, hi))
                        verify(target, ("rejects", b"\0a\0", jobs))
                        count += 1
    print(count, "small interval and splice combinations passed")


def changing(target, seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    def raw(n):
        return bytes((0, 0, 1, 17, 255)[pick(5)] for _ in range(n))

    runs = 0
    for length in (8, 16, 17):
        image = raw(2048)
        n, jobs = len(image), []
        for _ in range(length):
            edits = []
            for _ in range(1 + pick(5)):
                a = pick(n+1)
                b = a + pick(min(16, n-a)+1)
                patch = raw(pick(20))
                edits.append((a, b, patch))
                n += len(patch) - (b-a)
            lo, hi = pick(n//5), n-pick(n//5)
            jobs.append((tuple(edits), lo, hi))
        verify(target, ("rejects", image, tuple(jobs)))
        runs += length
    print("seed", seed, runs, "additional multi-edit reports passed")


def main(path):
    # Supply only the previously inspected source.
    spec = spec_from_file_location("reviewed_trial", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    generated(module)
    boundaries(module)
    finite(module)
    for seed in (1, 2):
        changing(module, seed)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B check.py PATH_TO_TRIAL_PY")
    main(Path(sys.argv[1]))
