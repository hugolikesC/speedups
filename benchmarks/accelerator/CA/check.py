"""Full frame checks, including the two distinct rounding steps."""

import re

import workload


SIZES = (0, 60, 90, 120, 150, 180, 200, 240, 300, 350, 400, 450, 500, 600,
         750, 900, 1000, 1250, 1500, 2000, 2500, 3000, 4000)


def integer(x):
    return type(x) is int and abs(x) < 2**63


def volume(code):
    rim, base, height, shrink = code.to_bytes(4, "big")
    assert min(rim, base, height) > 0
    # Frustum volume from the two diameters. Work in scaled mm to
    # independently account for shrinkage on each of the three lengths.
    top = rim * (1000 - shrink)
    bottom = base * (1000 - shrink)
    depth = height * (1000 - shrink)
    return 22 * depth * ((top + bottom)**2 - top * bottom) // (7 * 12 * 1000**4)


def printed(ml):
    return next(x for x in reversed(SIZES) if 10 * x <= 9 * ml)


def compare(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and initial == ()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    assert len(repr(payload).encode("ascii")) <= 1 << 20
    expected = []
    records, shapes = set(), set()
    count = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and changes == ()
        assert type(items) is tuple and 8 <= len(items) <= 2048
        count += len(items)
        answer = []
        for item in items:
            assert integer(item) and 0 <= item < 2**32
            raw = workload.score(item)
            assert integer(raw) and raw == volume(item)
            result = workload.post(raw)
            assert integer(result) and result == printed(raw)
            answer.append(result)
            records.add(item)
            shapes.add(item >> 8)
        expected.append(tuple(answer))
    assert 1024 <= count <= 24000
    actual = workload.special(payload)
    assert type(actual) is tuple and len(actual) == len(frames)
    assert all(type(row) is tuple and all(integer(x) for x in row) for row in actual)
    assert len(repr(actual).encode("ascii")) <= 1 << 20
    assert actual == tuple(expected)
    return actual, tuple(expected), (count, len(records), len(shapes))


def edges():
    def cylinder(diameter, depth, rate):
        return int.from_bytes(bytes((diameter, diameter, depth, rate)), "big")

    samples = (cylinder(100, 100, 0), cylinder(100, 100, 100), cylinder(100, 17, 0),
               cylinder(100, 18, 0), cylinder(140, 100, 0), cylinder(1, 1, 255),
               cylinder(255, 255, 0), cylinder(100, 100, 0))
    assert tuple(map(workload.score, samples)) == (785, 572, 133, 141, 1540, 0, 13028, 785)
    expected = (600, 500, 90, 120, 1250, 0, 4000, 600)
    frames = tuple(((), (samples[i:] + samples[:i]) * 16) for i in range(8))
    actual, _, _ = compare(((), frames))
    assert actual[0] == expected * 16

    # All possible one-byte shrinkage values, several different shapes,
    # then a repeat after the low-reuse path.
    rates = tuple(((), tuple(cylinder(d, 95, r) for r in range(256)))
                  for d in (40, 70, 100, 120, 140, 200, 40, 70))
    actual, _, _ = compare(((), rates))
    assert actual[:2] == actual[-2:]
    for v in SIZES[1:]:
        first = (10*v + 8) // 9
        assert workload.post(first - 1) < v == workload.post(first)


def main():
    labels = []
    previous = {}
    saved = []
    for seed in (1, 2):
        label = workload.label()
        assert type(label) is str and 1 <= len(label) <= 60
        assert re.fullmatch("[A-Za-z0-9 -]+", label)
        labels.append(label)
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert all(type(key) is str for key in cases)
        assert cases == workload.cases(seed)
        for name, payload in cases.items():
            actual, expected, counts = compare(payload)
            assert payload != previous.get(name)
            previous[name] = payload
            saved.append((actual, expected))
            different = sum(a != b for a, b in zip(actual, actual[1:]))
            assert different > 0
            print(seed, name, "frames", len(actual), "items", counts[0],
                  "distinct records", counts[1], "distinct shapes", counts[2],
                  "changed replies", different)
    assert labels[0] == labels[1]
    edges()
    assert all(actual == expected for actual, expected in saved)
    print("passed four generated streams and both edge streams")


if __name__ == "__main__":
    main()
