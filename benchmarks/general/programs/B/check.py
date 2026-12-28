"""Run with python3 -B check.py. Uses no clocks or third-party dependencies."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations_with_replacement
from pathlib import Path


def subject():
    spec = spec_from_file_location("range_trial", Path(__file__).with_name("trial.py"))
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def valid(value, depth=0):
    if type(value) is tuple:
        assert depth < 12
        for item in value:
            valid(item, depth + 1)
    elif type(value) is str:
        assert value.isascii()
    elif type(value) is int:
        assert value.bit_length() <= 256
    else:
        assert value is None or type(value) in (bytes, bool)


def reference(kind, data, lo, hi):
    part = data[lo:hi]
    if kind == "queue":
        # Each release date plus all following durations bounds completion.
        # Scan backwards without replaying the forward machine.
        duration = finish = 0
        for release, cost in reversed(part):
            duration += cost
            finish = max(finish, release + duration)
        return duration, max(finish, duration)
    if kind == "lines":
        starts = [-1] + [i for i, c in enumerate(part) if c == "\n"] + [len(part)]
        widths = [b - a - 1 for a, b in zip(starts, starts[1:])]
        return len(widths) - 1, widths[0], widths[-1], max(widths)
    if not part:
        return None
    fall = max(max(part[:i + 1]) - v for i, v in enumerate(part))
    return min(part), max(part), fall


def compare(t, payload):
    kind, data, ranges = payload
    expected = tuple(reference(kind, data, a, b) for a, b in ranges)
    for method in (t.direct, t.strong, t.optimized):
        got = method(payload)
        assert got == expected and repr(got) == repr(expected), (kind, method.__name__)
    return expected


def exercise(t):
    n = 0
    for kind, data in (("queue", ((4, 1), (4, 0), (29, 2), (30, 12))),
                       ("lines", "x\n\ny"), ("pressure", (9, -3, 12, 1))):
        spans = [(a, b) for a in range(5) for b in range(a, 5)]
        for a, b, c in combinations_with_replacement(spans, 3):
            compare(t, (kind, data, (c, a, b)))
            n += 1
        for reqs in ((), ((1, 1),), ((0, 4),) * 9, tuple(spans + spans[::-1])):
            compare(t, (kind, data, reqs))
            n += 1
        scan, join = t._operations(kind)
        for a, b in spans:
            for cut in range(a + 1, b):
                assert join(scan(data, a, cut), scan(data, cut, b)) == reference(kind, data, a, b)

    # Nested, touching and crossing groups with duplicate boundaries.
    requests = ((2, 15), (0, 17), (8, 13), (1, 3), (2, 10), (5, 5),
                (3, 8), (13, 17), (6, 12), (2, 15), (10, 11), (11, 12))
    for kind, data in (("lines", "\n" * 17), ("lines", "x" * 17),
                       ("pressure", tuple(-x * (1 << 180) for x in range(17))),
                       ("queue", tuple((i * i, 2 * i) for i in range(17)))):
        compare(t, (kind, data, requests))
        n += 1
    return n


def work(t, method, payload, expected):
    """Count calls, total raw span lengths and summary joins in a private import."""
    calls = units = joins = 0
    original = t._operations

    def instrument(kind):
        scan, join = original(kind)

        def read(data, lo, hi):
            nonlocal calls, units
            calls += 1
            units += hi - lo
            return scan(data, lo, hi)

        def merge(left, right):
            nonlocal joins
            joins += 1
            return join(left, right)
        return read, merge

    try:
        t._operations = instrument
        assert method(payload) == expected
    finally:
        t._operations = original
    return calls, units, joins


def main():
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    t = subject()
    labels = t.label()
    valid(labels)
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(x) is str and 0 < len(x) <= 80 for x in labels)
    print("Extra differential batches", exercise(t))
    saved, prior = [], {}
    print("Each triple gives scans, units and joins for direct, strong and optimized")
    for seed in (1, 2):
        inputs = t.cases(seed)
        assert type(inputs) is dict and tuple(inputs) == ("first", "second", "third", "adverse")
        assert inputs == subject().cases(seed)
        for name, payload in inputs.items():
            valid(payload)
            snapshot = repr(payload)
            assert len(snapshot) < 1 << 20
            expected = compare(t, payload)
            if name in prior:
                assert expected != prior[name][1] and payload != prior[name][0]
            prior[name] = (payload, expected)
            row = []
            for method in (t.direct, t.strong, t.optimized):
                result = method(payload)
                valid(result)
                assert result == expected and len(repr(result)) < 1 << 20
                saved.append((result, repr(expected)))
                row.append(work(t, method, payload, expected))
            assert repr(payload) == snapshot
            assert row[2][1] <= row[1][1] <= row[0][1]
            print(seed, name, *row)
    assert all(repr(value) == snapshot for value, snapshot in saved)
    print("Saved exact replies rechecked", len(saved))


if __name__ == "__main__":
    main()
