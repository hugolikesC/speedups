"""Check complete ordered parcel estimates and the finite projection."""

from string import ascii_letters, digits

import workload


def integer(value):
    assert type(value) is int and abs(value) < 2**63


def plain(value, length):
    assert type(value) is tuple and len(value) == length


def bounded(value):
    text = repr(value)
    assert text.isascii() and len(text) <= 1024 * 1024


def verify(payload):
    plain(payload, 2)
    bounded(payload)
    initial, frames = payload
    plain(initial, 0)
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    expected = []
    variants = set()
    classes = set()
    count = 0
    for frame in frames:
        plain(frame, 2)
        changes, items = frame
        plain(changes, 0)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        direct = []
        for item in items:
            integer(item)
            grams = workload.score(item)
            integer(grams)
            band = workload.post(grams)
            integer(band)
            assert 50 * (band - 1) < grams <= 50 * band
            direct.append(band)
            variants.add(item)
            classes.add(item % 100)
        count += len(items)
        expected.append(tuple(direct))
    assert 1024 <= count <= 24000
    expected = tuple(expected)
    actual = workload.special(payload)
    plain(actual, len(frames))
    bounded(actual)
    for row, reference in zip(actual, expected):
        plain(row, len(reference))
        for answer in row:
            integer(answer)
        assert row == reference
    return actual, expected, (len(frames), count, len(variants), len(classes))


def example():
    # Two tee grades straddle the 150 g boundary. The vest needs
    # fractional fabric mass rounded up. Colour has no effect.
    items = (10500, 10505, 10506, 20510, 10705, 10505, 20510, 10500)
    masses = (120, 150, 156, 88, 150, 150, 88, 120)
    bands = (3, 3, 4, 2, 3, 3, 2, 3)
    assert tuple(map(workload.score, items)) == masses
    assert tuple(map(workload.post, masses)) == bands

    # Exercise all cut and grade pairs across changing prefixes. Also
    # test the projection on signed integers outside catalogue use.
    high = 2**63 - 1
    frames = [((), items)]
    for prefix in (0, 1, -1, 403, -55, 10001, 91, 900):
        grid = tuple(prefix * 100 + (37 * j) % 100 for j in range(128))
        frames.append(((), grid + (high, -high)))
    actual, _, stats = verify(((), tuple(frames)))
    assert actual[0] == bands and stats[-1] == 100


def main():
    name = workload.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert all(c in ascii_letters + digits + " -" for c in name)
    example()
    previous = {}
    saved = []
    print("seed stream frames items distinct_variants distinct_classes")
    for seed in (1, 2):
        streams = workload.cases(seed)
        assert type(streams) is dict
        assert tuple(streams) == ("ordinary", "adverse")
        assert all(type(key) is str for key in streams)
        assert streams == workload.cases(seed)
        for kind, payload in streams.items():
            assert payload != previous.get(kind)
            previous[kind] = payload
            actual, expected, stats = verify(payload)
            saved.append((actual, expected))
            _, count, distinct, _ = stats
            if kind == "ordinary":
                assert distinct < count
            else:
                assert distinct == count
            print(seed, kind, *stats)
        assert streams == workload.cases(seed)
        assert workload.label() == name
    assert all(actual == expected for actual, expected in saved)
    print("PASS")


if __name__ == "__main__":
    main()
