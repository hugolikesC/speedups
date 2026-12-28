"""Deterministic checks for batch values, callback order and exceptions."""

import sys

import candidate


def transform(x):
    if type(x) is int:
        return (None, False, 0, x + 1, (x, -x))[x % 5]
    return x[::-1]


def check_plain(items):
    calls = []

    def record(x):
        calls.append(x)
        return transform(x)

    actual = candidate.run(record, items)
    expected = tuple(transform(x) for x in items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    positions = iter(items)
    for called in calls:
        assert any(x is called for x in positions)
    return calls


def forbidden(*args):
    raise AssertionError("input inspected by key operation")


class HostileType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Hostile(metaclass=HostileType):
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = __hash__ = forbidden


class IntSubclass(int, metaclass=HostileType):
    __eq__ = __ne__ = __hash__ = forbidden


def check_unkeyed(items):
    calls = []

    def record(x):
        calls.append(x)
        return type(x).__name__

    actual = candidate.run(record, items)
    assert type(actual) is tuple and actual == tuple(type(x).__name__ for x in items)
    assert len(calls) == len(items)
    assert all(got is want for got, want in zip(calls, items))


def check_errors(items, exception):
    calls = []

    def fail(x):
        calls.append(x)
        if x == 99:
            raise exception("conversion failed")
        return None

    try:
        candidate.run(fail, items)
    except BaseException as exc:
        assert type(exc) is (RuntimeError if exception is StopIteration else exception)
    else:
        raise AssertionError("callback failure was lost")
    assert calls[-1] == 99 and 100 not in calls and calls.count(99) == 1


def main():
    assert candidate.run(transform, ()) == ()
    assert candidate.run(transform, (0, 1, 2, 3, 4)) == (None, False, 0, 4, (4, -4))
    assert candidate.run(lambda x: 2 * x, (2, 1, 2) * 128) == (4, 2, 4) * 128
    assert candidate.run(lambda x: 3 * x, (2, 1, 2) * 128) == (6, 3, 6) * 128

    for n in (1, 15, 16, 255, 256, 2047, 2048, 2049, 4097):
        check_plain(tuple(range(n)))
        check_plain((4,) * n)
    cold = tuple(range(10000, 16144))
    hot = tuple(i % 23 for i in range(4096))
    check_plain(cold + hot)
    check_plain(hot + cold)
    check_plain(cold + hot + cold)
    check_plain(cold + (0, 1, 2) * 15)
    check_plain(cold[:4010] + hot[:231] + cold[4010:])
    check_plain(hot + (4,))
    check_plain(hot + (24,))
    assert check_plain(hot + (1, 24, 0, 23) * 512) == list(range(23)) + [24, 23]
    check_plain((-2, -1, 0, sys.hash_info.modulus, -sys.hash_info.modulus) * 550)
    check_plain(tuple("shelf-" + str(x % 33) for x in range(9000)))
    check_plain(tuple(bytes((x % 61, 0, 255)) for x in range(5001)))
    check_plain(tuple("".join(("cafe", chr(769))) for _ in range(100)))

    hostile = Hostile()
    for bad in (hostile, IntSubclass(1), True, False, 1.0, {}, [], "1", b"1"):
        check_unkeyed((1,) * 8200 + (bad,))
        check_unkeyed((bad, 1) * 40)
        check_unkeyed((bad,) * 37 if type(bad) is not str and type(bad) is not bytes
                      else (bad, 1) * 37)
    check_unkeyed((b"x", "x") * 50)
    check_unkeyed((True, 1, 1.0, False, 0) * 20)
    for exc in (KeyError, ValueError, StopIteration):
        for items in ((99,), (1, 99, 100), (True, 99, 100) * 20,
                      (3,) * 2048 + (3, 99, 100) * 128,
                      tuple(range(512)), (99,) * 300):
            check_errors(items, exc)


if __name__ == "__main__":
    main()
