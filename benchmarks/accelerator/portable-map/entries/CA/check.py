"""Differential and failure checks for the one-batch mapper."""

from sys import hash_info

import candidate


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected


def compare(function, items):
    calls = []

    def observed(item):
        calls.append(item)
        return function(item)

    expected = tuple(map(function, items))
    same(candidate.run(observed, items), expected)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    for called in calls:
        assert any(value == called for value in remaining)


def forbidden(*args):
    raise AssertionError("fallback compared, ordered or hashed a key")


class HostileType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Hostile(metaclass=HostileType):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


class SpecialInt(int, metaclass=HostileType):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


def describe(item):
    kind = type(item)
    if kind is bool:
        return False
    if kind is int:
        return 0
    if kind is SpecialInt:
        return None
    return kind.__name__


def fallback(items):
    calls = []

    def observe(item):
        calls.append(item)
        return describe(item)

    same(candidate.run(observe, items), tuple(map(describe, items)))
    assert len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))


def failure(items, target):
    for error in (ValueError("bad value"), StopIteration("early stop")):
        calls = []

        def throwing(x):
            calls.append(x)
            if x == target:
                raise error
            return x

        try:
            candidate.run(throwing, items)
        except (RuntimeError, ValueError) as caught:
            if isinstance(error, StopIteration):
                assert isinstance(caught, RuntimeError)
            else:
                assert caught is error
        else:
            raise AssertionError("callback failure was lost")
        assert calls[-1] == target and calls.count(target) == 1


def main():
    same(candidate.run(abs, ()), ())
    same(candidate.run(abs, (-4, 2, -4, 0)), (4, 2, 4, 0))
    cold = tuple(range(2048))
    hot = (-4, -3, -2, -1) * 512
    traffic = cold + hot + cold + hot + cold
    kinds = (None, False, 0, True, 1, (None, False, 0))
    for stream in (traffic, traffic[::-1], hot + cold, cold + hot):
        compare(lambda x: kinds[x % 6], stream)
    compare(abs, (1 << 300,) * 81)
    compare(abs, tuple(range(-5000, 5001)))
    compare(abs, tuple(i // 2 for i in range(10240)) + (0, 1) * 64)
    compare(lambda x: -x, tuple(i * hash_info.modulus + 7 for i in range(-5, 6)) * 90)
    for n in (1, 31, 32, 33, 511, 512, 2047, 2048, 2049, 4096, 4097):
        compare(str.upper, tuple("tile " + str(i % 4) for i in range(n)))
        compare(bytes.lower, (b"AA", b"Bb", b"", b"X") * (n // 4) + (b"END",))

    for last in (False, 1.0, {}, Hostile(), SpecialInt(1), "1", b"1"):
        fallback((1,) * 4097 + (last,))
    fallback((Hostile(),) * 72)
    fallback((SpecialInt(0),) * 64)
    fallback((True, False) * 64)
    fallback((-0.0, 0.0) * 64)
    fallback(({}, [], Hostile(), b"X", "X", True, 1) * 52)

    for items, target in (((0, 1, 2), 1), ((5,) * 64, 5), (hot, -2),
                          (cold, 73), (traffic, -3), (cold + hot, -4),
                          (hot + cold + hot, 11)):
        failure(items, target)

    # A second use of the very same callback must start with an empty lookup.
    observed = []

    def record(x):
        observed.append(x)
        return x

    for _ in range(2):
        observed.clear()
        same(candidate.run(record, hot), hot)
        assert observed and observed[0] == -4
    print("Passed value, type, order, fallback, exception and isolation checks.")


if __name__ == "__main__":
    main()
