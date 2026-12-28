"""Verify the two rounding steps and the complete ordered display replies."""

from workload import cases, label, post, score, special


def check_repr(obj):
    text = repr(obj)
    assert text.isascii() and len(text) <= (1 << 20)


def direct(item):
    assert type(item) is int and 0 <= item < 65536
    value = score(item)
    assert type(value) is int and abs(value) < 2**63
    # Check the half-open rounding intervals independently of integer division.
    assert -125 <= 9 * item - 250 * value < 125
    height = post(value)
    assert type(height) is int and 0 <= height <= 24
    assert 20 * height - 10 <= value
    assert height == 24 or value < 20 * height + 10
    return height


def verify(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for index, (row, wanted) in enumerate(zip(actual, expected)):
        assert type(row) is tuple and len(row) == len(wanted)
        assert all(type(v) is int and abs(v) < 2**63 for v in row)
        assert row == wanted, index


def exercise(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and not initial
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    count = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and not changes
        assert type(items) is tuple and 8 <= len(items) <= 2048
        count += len(items)
    assert 1024 <= count <= 24000
    check_repr(payload)
    expected = tuple(tuple(direct(item) for item in items) for _, items in frames)
    actual = special(payload)
    verify(actual, expected)
    check_repr(actual)
    return actual, expected


def hand_example():
    # Values either side of the first two rises and the saturation threshold.
    sample = (0, 125, 263, 264, 819, 820, 1000, 2500,
              5000, 7500, 10000, 12500, 13041, 13042, 65535, 264)
    tenths = (0, 5, 9, 10, 29, 30, 36, 90, 180, 270, 360, 450, 469, 470, 2359, 10)
    heights = (0, 0, 0, 1, 1, 2, 2, 5, 9, 14, 18, 23, 23, 24, 24, 1)
    assert tuple(map(score, sample)) == tenths
    assert tuple(map(post, tenths)) == heights
    payload = ((), (((), sample * 8),) * 8)
    actual, _ = exercise(payload)
    verify(actual, (heights * 8,) * 8)


def whole_domain():
    # Four independent jobs keep all frames and total counts within the contract.
    for base in range(0, 65536, 16384):
        frames = tuple(((), tuple(range(i, i + 2048)))
                       for i in range(base, base + 16384, 2048))
        exercise(((), frames))


def main():
    name = label()
    assert type(name) is str and 1 <= len(name) <= 60 and name.isascii()
    assert all(c.isalnum() or c in " -" for c in name)
    previous = {}
    retained = []
    print("seed stream frames requests distinct_readings")
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs["ordinary"] != jobs["adverse"]
        for mode, payload in jobs.items():
            assert payload != previous.get(mode)
            previous[mode] = payload
            result, expected = exercise(payload)
            retained.append((result, expected))
            frames = payload[1]
            shorter, _ = exercise(((), frames[:16]))
            verify(shorter, expected[:16])
            requests = [item for _, items in frames for item in items]
            print(seed, mode, len(frames), len(requests), len(set(requests)))
        assert cases(seed) == jobs and label() == name
    hand_example()
    whole_domain()
    for result, expected in retained:
        verify(result, expected)
    print("PASS")


if __name__ == "__main__":
    main()
