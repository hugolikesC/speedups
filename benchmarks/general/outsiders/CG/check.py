"""Compare complete timetable columns with an independent per-trip expansion."""

import importlib.util
import sys

from workloads import cases, label, special


def scalar(payload):
    data, (_, count, groups, programs, tables) = payload
    width = 1 + len(tables)
    result = [bytearray() for _ in range(count * width)]
    for trip in data:
        start = groups[trip] * width
        result[start].append(programs[trip])
        for j, table in enumerate(tables, 1):
            t = table[trip]
            if t != 255:
                result[start + j].append(t)
    return tuple(map(bytes, result))


def compare(target, payload):
    data, spec = payload
    assert type(payload) is tuple and type(data) is bytes and type(spec) is tuple
    kind, count, groups, programs, tables = spec
    assert kind == "print" and type(count) is int and count > 0
    assert type(tables) is tuple and max(groups) < count
    assert all(type(t) is bytes and len(t) == 256 for t in (groups, programs) + tables)
    assert len(repr(payload)) < 2**20
    expected = scalar(payload)
    assert len(repr(expected)) < 2**20
    for method in (special, target.direct, target.strong, target.optimized):
        answer = method(payload)
        assert type(answer) is tuple and all(type(x) is bytes for x in answer)
        assert answer == expected, method.__name__
    return sum(map(len, expected))


def edges():
    codes = bytes(range(256))
    skip = b"\xff" * 256
    zero = bytes(256)
    groups = bytes(i % 2 for i in range(256))
    # Group 2 is empty. A primary value of 255 is an ordinary byte.
    spec = ("print", 3, groups, skip, (zero, skip, codes, codes))
    yield b"", spec
    yield bytes((255, 254, 255, 0, 1)), spec
    yield codes[::-1] * 5, spec
    yield codes, ("print", 1, zero, codes, ())
    # One route per group. The same route sometimes skips a stop and
    # can have different minute offsets on trips that serve that stop.
    partial = bytes(255 if i % 3 else i % 127 for i in range(256))
    another = bytes(255 if i % 3 else 130 for i in range(256))
    aliased = ("print", 2, groups, groups, (partial, another, codes, skip))
    for n in (1024, 1025, 1792):
        yield (codes * 7)[:n], aliased
    yield b"\x07" * 2048, aliased


def main(path):
    spec = importlib.util.spec_from_file_location("source_trial", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    prior = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert cases(seed) == jobs
        for name, job in jobs.items():
            if prior is not None:
                assert prior[name][0] != job[0] and prior[name][1] != job[1]
            trips, (_, _, groups, _, stops) = job
            assert len({groups[x] for x in trips}) == (4 if name == "ordinary" else 1)
            for i in range(256):
                times = [table[i] for table in stops if table[i] != 255]
                assert times and all(a < b for a, b in zip(times, times[1:]))
            total = compare(target, job)
            print(seed, name, len(trips), "departures,", total, "output bytes")
        prior = jobs
    count = 0
    for payload in edges():
        compare(target, payload)
        count += 1
    print("All cases and", count, "edge jobs passed.")


if __name__ == "__main__":
    main(sys.argv[1])
