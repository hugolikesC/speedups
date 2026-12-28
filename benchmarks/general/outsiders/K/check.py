"""Run python3 -B check.py PATH_TO_TRIAL_PY after inspecting the target."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from struct import pack
from sys import argv

from workloads import cases, label, special


def reference(payload):
    kind, frames = payload
    assert type(kind) is str and kind == "signal" and type(frames) is tuple
    answers = []
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        datum, data = frame
        assert type(datum) is int and -(2**31) <= datum < 2**31
        assert type(data) is bytes and len(data) % 16 == 0
        values = []
        for start in range(0, len(data), 16):
            samples = sorted(int.from_bytes(data[i:i+2], "big", signed=True) - datum
                             for i in range(start, start + 16, 2))
            values.append((samples[0], samples[-1]))
        answers.append(tuple(values))
    return tuple(answers)


def exact(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for report, target in zip(actual, expected):
        assert type(report) is tuple and len(report) == len(target)
        for pair, bounds in zip(report, target):
            assert type(pair) is tuple and len(pair) == 2
            assert type(pair[0]) is type(pair[1]) is int
            assert pair == bounds, (pair, bounds)


def verify(subject, payload):
    expected = reference(payload)
    assert type(payload) is tuple and len(payload) == 2
    assert max(len(repr(payload)), len(repr(expected))) < 2**20
    for method in (special, subject.direct, subject.strong, subject.optimized):
        answers = method(payload)
        exact(answers, expected)
        for k in (0, 1, len(expected) // 2):
            exact(method((payload[0], payload[1][:k])), expected[:k])
        exact(answers, expected)
    return sum(map(len, expected))


def overlap(frames):
    """Count matching records as a multiset, regardless of their positions."""
    previous, shared = None, 0
    for _, data in frames:
        cells = Counter(data[i:i+16] for i in range(0, len(data), 16))
        if previous is not None:
            shared += sum((previous & cells).values())
        previous = cells
    return shared


def edges():
    extreme = pack(">8h", -32768, 32767, 0, -1, 3, 4, -6, -3)
    flat = pack(">8h", *([17] * 8))
    yield ()
    yield ((0, b""), (0, b""), (-(2**31), extreme), (2**31-1, extreme), (0, b""))

    def tile(k):
        return pack(">8h", k, -k, k+1, -k-2, 16, 9, k+3, k-7)

    # Horizontal and vertical movements in both directions. One strip
    # changes despite a genuine translation elsewhere in the image.
    def view(x, y):
        return b"".join(tile(i + 60*j) for j in range(y, y+6) for i in range(x, x+20))
    start, shifted = view(8, 4), view(5, 3)
    border = shifted[:32] + extreme + shifted[48:]
    damaged = shifted[:48*16] + extreme + shifted[49*16:]
    yield tuple((2, data) for data in (start, shifted, start, border, view(17, 7), start))
    yield tuple((2, data) for data in (start, damaged, start, shifted))
    yield ((1, start), (1, start), (27, start), (1, shifted), (1, start))
    # A byte match off the record boundary does not prove a match of cells.
    yield ((0, b"!" + start[:-1]), (0, start), (0, b"!" + start[:-1]))
    # Repeated anchors, changed neighbours and partial final rows.
    repeated = flat * 120
    yield ((-8, repeated), (-8, extreme + flat * 118 + extreme),
           (-8, repeated), (-8, flat * 119), (-8, flat * 119))
    # Different numbers of whole records around common block boundaries.
    for n in (31, 32, 33, 63, 64, 65, 97):
        data = b"".join(tile(i) for i in range(n))
        insertion = data[:80] + extreme + data[80:]
        yield ((4, data), (4, insertion), (4, data), (4, data[:-16] + flat))


def main(path):
    spec = spec_from_file_location("reviewed_source", path)
    subject = module_from_spec(spec)
    spec.loader.exec_module(subject)
    names = label()
    assert type(names) is tuple and len(names) == len(set(names)) == 2
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        assert jobs["ordinary"][1][0] == jobs["adverse"][1][0]
        for name, payload in jobs.items():
            assert payload != previous.get(name)
            previous[name] = payload
            frames = payload[1]
            assert len(frames) == 12 and all(len(data) == 20*12*16 for _, data in frames)
            rows = verify(subject, payload)
            print(seed, name, rows, "ordered pairs,", overlap(frames),
                  "multiset matches in", rows - 240, "cells after the first frame")
    tests = tuple(edges())
    total = sum(verify(subject, ("signal", f)) for f in tests)
    print(len(tests), "edge streams,", total, "pairs per method. Full and prefix checks passed.")


if __name__ == "__main__":
    if not __debug__ or len(argv) != 2:
        raise SystemExit("Run python3 -B check.py PATH_TO_TRIAL_PY with assertions")
    main(argv[1])
