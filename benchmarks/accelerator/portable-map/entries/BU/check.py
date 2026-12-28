"""Differential checks for ordered mapping and the exact-type guard."""

from candidate import run


def transform(x):
    if type(x) is int:
        if x == 0:
            return None
        if x == 1:
            return False
        return x * 3 - 6
    return x[::-1]


def check(items):
    calls = []

    def traced(x):
        calls.append(x)
        return transform(x)

    expected = tuple(map(transform, items))
    actual = run(traced, items)
    assert type(actual) is tuple and actual == expected
    assert all(type(a) is type(b) for a, b in zip(actual, expected))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    positions = iter(items)
    assert all(x in positions for x in calls)


def forbidden(*args):
    raise AssertionError("unexpected operation on a key")


class HostileType(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Hostile(metaclass=HostileType):
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = forbidden


class IntChild(int):
    __hash__ = __eq__ = __ne__ = __lt__ = forbidden


def check_fallback(items):
    calls = []

    def traced(x):
        calls.append(x)
        return 0 if type(x) is int else False

    actual = run(traced, items)
    assert type(actual) is tuple and len(actual) == len(items) == len(calls)
    assert all(x is y for x, y in zip(items, calls))
    for x, value in zip(items, actual):
        if type(x) is int:
            assert type(value) is int and value == 0
        else:
            assert value is False


def check_error(items, failure):
    def callback(x):
        if x == -99:
            raise failure
        return transform(x)

    try:
        run(callback, items)
    except Exception as caught:
        if type(failure) is StopIteration:
            assert type(caught) is RuntimeError
        else:
            assert caught is failure
    else:
        raise AssertionError("an error was lost")


def main():
    assert run(transform, (0, 1, 2, 5, -1)) == (None, False, 0, 9, -9)
    for n in (0, 1, 2, 3, 31, 63, 64, 65, 511, 512, 513):
        check((1,) * n)
        check(tuple(range(n)))

    distinct = tuple(range(5003))
    bursts = tuple(x for x, length in ((-1, 3), (-2, 1701), (1, 17),
                                       (0, 2213), (2, 301), (1 << 180, 907))
                   for _ in range(length))
    traffic = distinct + bursts
    assert len(traffic) > 8192
    check(traffic)
    check(traffic[::-1])
    check(tuple(str(x) for x in traffic))
    check(tuple(str(x).encode("ascii") for x in reversed(traffic)))

    hot = (0, 1, -1, -2) * 128
    check(hot * 3 + hot[::-1] + hot[:101] + tuple(range(100, 511)))
    check(hot + hot[:-1] + (9,))
    check(tuple(i * 512 + max(0, j - 1) for i in range(20) for j in range(512)))
    for tail in (True, 1.0, {}, b"1", "1", IntChild(1), Hostile()):
        check_fallback((1,) * 2000 + (tail,))
    for value in (False, 0.0, {}, IntChild(4), Hostile()):
        check_fallback((value,) * 160)
    check_fallback((b"x", "x", 1, True) * 100)

    errors = ((-99,), (0, -99), (1, -99, 2), (-99,) * 512,
              distinct + (-99, 8, 7), (0, 1, -99, 3) * 128,
              hot + hot[:321] + (-99,) + tuple(range(190)),
              hot + (-99, True))
    for items in errors:
        for failure in (StopIteration(), KeyError("missing"), ValueError("bad")):
            check_error(items, failure)

    assert run(lambda x: None, hot) == (None,) * len(hot)
    assert run(lambda x: x, hot) == hot
    check(hot)
    check(hot)
    print("Ordered mapping checks passed")


if __name__ == "__main__":
    main()
