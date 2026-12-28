"""Check complete ordered case allocations, including changes of source."""

from itertools import product
import re

import workload


def integer(x):
    return type(x) is int and abs(x) < 2**63


def reference(item):
    target, shelf, depot, reserved, local, pending, mode = item.to_bytes(7, "little")
    candidates = [0]
    if mode in (1, 3):
        candidates.append(depot - reserved)
    if mode in (2, 3):
        candidates.append(local - pending)
    units = min(max(0, target - shelf), max(candidates))
    return units, units // 6


def direct(items):
    result = []
    for item in items:
        assert integer(item) and 0 <= item < 2**50
        units = workload.score(item)
        cases = workload.post(units)
        assert integer(units) and integer(cases)
        assert (units, cases) == reference(item)
        result.append(cases)
    return tuple(result)


def compact(value):
    assert len(repr(value).encode("ascii")) <= 2**20


def verify(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and not initial
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    compact(payload)
    expected = []
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and not changes
        assert type(items) is tuple and 8 <= len(items) <= 2048
        expected.append(direct(items))
    assert 1024 <= sum(map(len, expected)) <= 24000
    result = workload.special(payload)
    assert type(result) is tuple and len(result) == len(frames)
    compact(result)
    for actual, wanted in zip(result, expected):
        assert type(actual) is tuple and all(integer(x) for x in actual)
        assert actual == wanted
    return result, tuple(expected)


def edges():
    def line(*values):
        return int.from_bytes(bytes(values), "little")

    # Verify the monotone rule over the complete possible balance range.
    scale = tuple(workload.post(n) for n in range(-255, 256))
    assert all(integer(v) for v in scale)
    assert scale == tuple(max(0, n) // 6 for n in range(-255, 256))
    assert all(a <= b for a, b in zip(scale, scale[1:]))

    # A gap of 19 units. The depot can send 11 units, the local bin 19.
    sample = tuple(line(31, 12, 23, 12, 29, 10, mask) for mask in range(4))
    sample += (
        line(31, 12, 30, 12, 29, 10, 3),  # 18 already covers three cases
        line(6, 1, 18, 2, 0, 0, 1),       # room for only five units
        line(24, 25, 0, 0, 70, 0, 2),     # full shelf
        line(255, 0, 0, 255, 255, 0, 3),
    )
    assert tuple(map(workload.score, sample)) == (0, 11, 19, 19, 19, 5, 0, 255)
    assert direct(sample) == (0, 1, 3, 3, 3, 0, 0, 42)
    # Cover independent deficits and capacities on both sides of case cutoffs.
    gaps = (-255, -1, 0, 5, 6, 11, 12, 17, 18, 255)
    pairs = tuple((max(0, x), max(0, -x)) for x in gaps)
    grid = tuple(line(*need, *a, *b, mask)
                 for need, a, b, mask in product(pairs, pairs, pairs, range(4)))
    frames = [((), sample)]
    frames.extend(((), grid[i:i + 160]) for i in range(0, len(grid), 160))
    frames.append(((), sample[::-1] + sample))
    return verify(((), tuple(frames)))


def main():
    name = workload.label()
    assert type(name) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,60}", name)
    saved = [edges()]
    for seed in (1, 2):
        jobs = workload.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == workload.cases(seed)
        if seed == 1:
            first = jobs
        for kind, job in jobs.items():
            if seed == 2:
                assert first[kind] != job
            saved.append(verify(job))
            items = tuple(i for _, row in job[1] for i in row)
            if kind == "ordinary":
                masks = [tuple(i >> 48 for i in row) for _, row in job[1]]
                assert all(sum(x != y for x, y in zip(a, b)) == 16
                           for a, b in zip(masks, masks[1:]))
            print(seed, kind, len(job[1]), "frames", len(items), "items",
                  len(set(items)), "distinct items", len(set(map(workload.score, items))),
                  "unit scores", len({x for row in saved[-1][0] for x in row}), "case counts")
        assert jobs == workload.cases(seed)
    for actual, expected in saved:
        assert actual == expected
    print("Direct, independent and specialist answers agree, including retained replies.")


if __name__ == "__main__":
    main()
