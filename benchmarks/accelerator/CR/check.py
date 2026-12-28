"""Verify complete online rankings from freshly evaluated requests."""

import re

import workload as w


def integer(value):
    assert type(value) is int and abs(value) < 2**63


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    limits = {"delay_%02d" % i: 127 for i in range(12)}
    limits.update(("start_%d" % i, 127) for i in range(8))
    limits.update(("entries_%d" % i, 10000) for i in range(8))

    def fields(pairs):
        assert type(pairs) is tuple
        seen = set()
        for pair in pairs:
            assert type(pair) is tuple and len(pair) == 2
            name, value = pair
            assert type(name) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", name)
            assert name in limits and name not in seen
            seen.add(name)
            integer(value)
            assert 0 <= value <= limits[name]
        return seen

    assert fields(initial) == set(limits) and 1 <= len(initial) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        fields(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert 1 <= w.k() <= min(256, len(items))
        for item in items:
            integer(item)
            assert 0 <= item < 12 * 128
        total += len(items)
    assert 1024 <= total <= 24000
    text = repr(payload)
    assert text.isascii() and len(text) <= 1 << 20
    return text, total


def direct(payload):
    initial, frames = payload
    fields = dict(initial)
    results = []
    projections = set()
    for changes, items in frames:
        fields.update(changes)
        values = []
        for item in items:
            raw = w.score(item, fields.__getitem__)
            integer(raw)
            value = w.post(raw)
            integer(value)
            values.append(value)
        projections.add(tuple(values))
        order = sorted(range(len(items)), key=lambda i: (-values[i], i))
        results.append(tuple(order[:w.k()]))
    return tuple(results), len(projections)


def compare(payload):
    expected, distinct = direct(payload)
    actual = w.special(payload)
    assert type(actual) is tuple and len(actual) == len(expected)
    for index, (reply, target) in enumerate(zip(actual, expected)):
        assert type(reply) is tuple and len(reply) == w.k()
        assert all(type(i) is int for i in reply)
        assert reply == target, (index, reply, target)
    assert repr(actual).isascii() and len(repr(actual)) <= 1 << 20
    return actual, expected, distinct


def edges():
    # One wave of twelve gives 1, 2, 5, 2, 1 rounded arrivals. Gate 1 is
    # two minutes behind gate 0. Position 6 is a duplicate of position 2.
    initial = tuple(("delay_%02d" % i, 0) for i in range(12))
    initial += tuple(("start_%d" % i, 0) for i in range(8))
    initial += tuple(("entries_%d" % i, 0) for i in range(8))
    items = (0, 1, 2, 3, 4, 5, 2, 128, 129, 130, 131, 132, 133, 134, 135, 136)
    frames = (((("delay_01", 2), ("entries_0", 12)), items),
              ((("entries_0", 0),), items),
              ((("entries_0", 1), ("delay_00", 1)), items[::-1]))
    expected = ((2, 6, 11, 1, 3, 10, 12, 0, 4, 9, 13, 5),
                tuple(range(12)), tuple(range(12)))
    assert compare((initial, frames))[0] == expected
    assert w.post(4) == 0 and w.post(5) == 1 and w.post(15) == 2

    # Check every slot at both extremes, simultaneous wave edits, a no-op,
    # and an overlapping pair whose combined rounding differs from rounding
    # each wave independently.
    all_items = tuple(range(12 * 128))
    late = tuple(("start_%d" % i, 127) for i in range(8))
    full = tuple(("entries_%d" % i, 10000) for i in range(8))
    lags = tuple(("delay_%02d" % i, 127) for i in range(12))
    tests = (
        ((("entries_0", 3), ("entries_1", 3)), all_items),
        (late + full, all_items[::-1]),
        (lags, all_items),
        (lags, (1535,) * 2048),
        ((("start_0", 0),), all_items),
        ((), (1535, 0, 127, 128) * 5),
        (initial, all_items),
        ((), all_items[::-1]),
    )
    payload = initial[::-1], tests
    validate(payload)
    fields = dict(initial)
    fields.update(tests[0][0])
    assert w.score(0, fields.__getitem__) == 6
    compare(payload)


def main():
    label = w.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", label)
    assert type(w.k()) is int and w.k() == 12
    previous = {}
    saved = []
    for seed in (1, 2):
        jobs = w.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == w.cases(seed)
        assert label == w.label()
        for kind, payload in jobs.items():
            before, total = validate(payload)
            if seed == 2:
                assert payload != previous[kind]
            previous[kind] = payload
            actual, expected, distinct = compare(payload)
            saved.append((actual, expected))
            assert repr(payload) == before
            # Stop and restart on isolated frame prefixes, including one
            # shorter than a panel rotation.
            initial, frames = payload
            for stop in (2, 11):
                assert w.special((initial, frames[:stop])) == expected[:stop]
            assert len(set(actual)) > 1
            print(seed, kind, len(frames), "frames", total, "items",
                  distinct, "distinct projected vectors")
    edges()
    for actual, expected in saved:
        assert actual == expected
    print("Exact rankings, hand cases, truncated runs and retained replies passed")


if __name__ == "__main__":
    main()
