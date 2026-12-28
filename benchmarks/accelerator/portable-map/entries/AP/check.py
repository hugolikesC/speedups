"""Deterministic differential checks for the bounded map."""

from candidate import run


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected


def check(rows, function):
    calls = []

    def observed(x):
        calls.append(x)
        return function(x)

    expected = tuple(function(x) for x in rows)
    actual = run(observed, rows)
    same(actual, expected)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(rows))
    remaining = iter(rows)
    assert all(x in remaining for x in calls)
    return actual


def forbidden(*args):
    raise AssertionError("unexpected key operation")


class HostileType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Hostile(metaclass=HostileType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = __bool__ = forbidden


class SpecialInt(int, metaclass=HostileType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def fallback(rows):
    calls = []

    def record(x):
        calls.append(x)
        return False if type(x) is bool else None

    actual = run(record, rows)
    assert len(calls) == len(rows)
    assert all(a is b for a, b in zip(calls, rows))
    same(actual, tuple(False if type(x) is bool else None for x in rows))


def classify(value):
    if value == -1:
        return None
    if value == -2:
        return False
    return value % 11


def failures():
    changed = tuple(range(256)) + tuple(range(255)) + (999, 1000)
    for rows, target in (
        ((2,), 2),
        ((2,) * 90, 2),
        ((1, 2) * 100, 2),
        ((1, 2) * 128 + (1, 2, 3) * 100, 3),
        (changed, 999),
        ((1,) * 90 + (True, 2), 2),
    ):
        for error in (KeyError, ValueError, StopIteration):
            called = []

            def fail(x):
                called.append(x)
                if x == target:
                    raise error("test")
                return x

            try:
                run(fail, rows)
            except Exception as caught:
                expected = RuntimeError if error is StopIteration else error
                assert type(caught) is expected and called[-1] == target
                assert called.count(target) == 1
            else:
                raise AssertionError("exception lost")


def main():
    same(run(classify, ()), ())
    same(run(classify, (-2, 0, 12, -1, 12)), (False, 0, 1, None, 1))
    for n in (1, 63, 64, 65, 255, 256, 257, 271, 272, 273):
        check((4,) * n, classify)
        check(tuple(i % 9 - 2 for i in range(n)), classify)

    # Include the colliding integer keys -1 and -2, with distinct results.
    check((-1, -2, 0, 1 << 190, -(1 << 190)) * 604, classify)
    for period in (3, 17, 71, 129, 240, 241, 255, 256, 257, 337, 513, 779):
        pattern = tuple(range(period))
        check(pattern * (3 + 1024 // period), classify)

    cold = tuple(range(17000, 34000))
    shared = tuple(range(337)) * 15
    check(cold + shared + cold[::-1], classify)
    check(shared + cold + shared, classify)

    # Disjoint pools force replacement of retained individual values.
    pools = tuple(200 * page + j % 200 for page in range(15) for j in range(256))
    check(pools + pools[:257], classify)
    page = tuple(range(256))
    false_match = page[-16:] * 15 + page[-16:-1] + (-2,)
    check(page + false_match + page + (-7, 0, 1), classify)

    labels = tuple("row " + str(i % 23) for i in range(2100))
    check(labels, lambda x: (x.upper(), len(x)))
    check(tuple(x.encode("ascii") for x in labels), lambda x: x[-2:])
    for obj in (Hostile(), SpecialInt(3), {}, [], False, 1.0):
        fallback((obj,) * 310)
        fallback((3,) * 840 + (obj,))
    fallback((1, True, 0.0, -0.0, "3", b"3", {}, Hostile()) * 90)
    failures()

    saved = check(shared, lambda x: x + 1)
    check(shared, lambda x: x - 1)
    same(saved, tuple(x + 1 for x in shared))


if __name__ == "__main__":
    main()
