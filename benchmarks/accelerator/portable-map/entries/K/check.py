"""Deterministic differential checks for the batch map."""

import candidate


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for left, right in zip(actual, expected):
            same(left, right)
    else:
        assert actual == expected


def exercise(items, transform):
    expected = tuple(transform(item) for item in items)
    calls = []

    def record(item):
        calls.append(item)
        return transform(item)

    same(candidate.run(record, items), expected)
    # On eligible batches only, calls must form an ordered subsequence that
    # covers every distinct argument in order of its first occurrence.
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    for called in calls:
        assert any(value == called for value in remaining)
    return calls


def forbidden(*args):
    raise AssertionError("unexpected key operation")


class Meta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Hostile(metaclass=Meta):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden
    __lt__ = __le__ = __ge__ = __gt__ = forbidden


class Label(str):
    __eq__ = __ne__ = __hash__ = forbidden


def direct_only(items):
    calls = []

    def record(x):
        calls.append(x)
        return type(x).__name__

    same(candidate.run(record, items), tuple(type(x).__name__ for x in items))
    assert len(calls) == len(items)
    assert all(x is y for x, y in zip(calls, items))


def failure(items, error):
    calls = []
    reason = error("failed input")
    expected = RuntimeError if error is StopIteration else error

    def apply(x):
        calls.append(x)
        if x == -99:
            raise reason
        return x

    try:
        candidate.run(apply, items)
    except expected as exc:
        assert type(exc) is expected
        assert error is StopIteration or exc is reason
        assert calls[-1] == -99 and calls.count(-99) == 1
        assert tuple(dict.fromkeys(calls)) == tuple(
            dict.fromkeys(items[:items.index(-99) + 1])
        )
    else:
        raise AssertionError("callback error was lost")


def classify(k):
    return (None, False, 0, True, (k, k // 2))[k % 5]


def main():
    same(candidate.run(forbidden, ()), ())
    same(candidate.run(lambda x: x * x - 3, (5, -2, 5, 0)), (22, 1, 22, -3))
    for n in (1, 31, 32, 33, 4095, 4096, 4097, 8192, 8193):
        exercise(tuple(i % 13 for i in range(n)), classify)
        exercise(tuple(range(n)), classify)

    assert exercise(("panel",) * 9000, lambda x: None) == ["panel"]
    labels = tuple("cue " + str(i % 23) for i in range(8500))
    exercise(labels + ("", "α", "K", "α"), str.casefold)
    exercise(tuple(bytes([i % 7, 0, 255]) for i in range(9200)), lambda b: b[::-1])
    exercise((-1, -2, 0, 1 << 250, -1, -2) * 1800, classify)

    fresh = tuple(range(5500))
    repeated = (-1, -2, -3, -4, -5) * 1500
    for data in (fresh + repeated, repeated + fresh, fresh + repeated + fresh):
        exercise(data, classify)
    # A full table, a late miss, repeated new keys and a cached singleton tail.
    full = tuple(range(4096))
    data = full + full[:2047] + (8000,) + (8000, 0) * 1024 + (0,)
    assert exercise(data, classify) == list(full) + [8000]
    exercise(full + (9000,) * 2048 + full + (10000,), classify)

    bad = Hostile()
    for items in (
        (True, False) * 50, (1, True, 1.0) * 50, (2.5,) * 100, ({},) * 70,
        (bad,) * 90, (Label("cue"),) * 90, ("cue",) * 9000 + (Label("cue"),),
        (1,) * 8192 + (True,), (1,) * 9000 + (bad,),
        (b"cue",) * 5000 + ("cue",) + (b"cue",) * 5000,
    ):
        direct_only(items)

    for data in (
        (1, -99, 3), (-99,) * 40, (1, 2, 1, -99, 3) * 90,
        (1, 2) * 4096 + (-99,), full + (2, -99, 3) * 1800,
        (1,) * 42 + (-99, True),
    ):
        for error in (KeyError, ValueError, StopIteration):
            failure(data, error)

    # A second job over exactly the same items has its own values and calls.
    assert exercise(labels, lambda x: False)
    assert exercise(labels, lambda x: 0)
    print("Checks passed.")


if __name__ == "__main__":
    main()
