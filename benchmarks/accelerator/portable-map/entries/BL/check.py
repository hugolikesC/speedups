"""Deterministic checks for value reuse, call order and direct fallback."""

from sys import hash_info

import candidate


def check(function, items):
    expected = tuple(map(function, items))
    calls = []

    def record(key):
        calls.append(key)
        return function(key)

    actual = candidate.run(record, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    # Every call belongs to a distinct position in forward order.
    positions = iter(items)
    assert all(key in positions for key in calls)


def forbidden(*args):
    raise AssertionError("unexpected comparison or hash")


class HostileType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Hostile(metaclass=HostileType):
    __eq__ = __ne__ = __hash__ = __lt__ = forbidden


class SpecialBytes(bytes):
    __eq__ = __ne__ = __hash__ = __lt__ = forbidden


class SpecialInt(int):
    __eq__ = __ne__ = __hash__ = __lt__ = forbidden


def fallback(items):
    calls = []

    def record(x):
        calls.append(x)
        return type(x).__name__

    got = candidate.run(record, items)
    assert type(got) is tuple and got == tuple(type(x).__name__ for x in items)
    assert len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))


def errors(items, failing):
    for error in (KeyError, ValueError, StopIteration):
        called = []

        def fail(x):
            called.append(x)
            if x == failing:
                raise error("bad label")
            return x

        try:
            candidate.run(fail, items)
        except Exception as exc:
            assert type(exc) is (RuntimeError if error is StopIteration else error)
            assert called[-1] == failing and called.count(failing) == 1
        else:
            raise AssertionError("missing callback error")


def classify(x):
    return (None, False, 0, b"west", "east")[x % 5]


def main():
    assert candidate.run(classify, (4, 0, 1, 3)) == ("east", None, False, b"west")
    check(classify, ())
    check(classify, (2, 1, 1))
    check(classify, (4, 0, 1, 3, 2) * 19)
    check(len, tuple("bay-%d" % (i % 29) for i in range(1103)))
    check(classify, tuple((i % 19 - 9) * hash_info.modulus for i in range(1041)))

    cold = tuple(b"ticket-%d" % i for i in range(5017))
    hot = tuple(b"route-%d" % (i % 17) for i in range(5393))
    check(bytes.upper, cold + hot)
    check(len, hot + cold)
    check(bytes.lower, hot)
    check(len, (b"same",) * 8193)
    check(classify, tuple(range(1536)) * 7 + tuple(range(130)))

    # A false period, middle-key coincidences and a growing value index.
    check(classify, tuple(i if i != 256 else 0 for i in range(512)))
    first = tuple(range(256)) * 2
    check(classify, first + first[:256] + (-1,) + first[257:])
    check(classify, tuple(256 * j + (i % 256) for j in range(12) for i in range(512)))
    check(classify, tuple((i * i + 3 * i) % 37 for i in range(1701)))

    for last in (True, 1.0, SpecialInt(1), Hostile(), {}, b"one", "one"):
        fallback((1,) * 1100 + (last,))
    fallback((b"abc",) * 8192 + (SpecialBytes(b"abc"),))
    fallback(("x",) * 151 + (b"x",))
    fallback((True, False) * 32)
    fallback((1.0, -0.0, float("nan")) * 32)
    fallback((Hostile(),) * 35)
    fallback((SpecialBytes(b"x"),) * 35)
    fallback(({"a": 0},) * 40)

    errors((2, 3, 4), 3)
    errors(tuple(range(96)), 41)
    errors((3, 1, 4, 1) * 160, 4)
    errors((1,) * 512 + (1, 7, 8) * 100, 7)
    assert candidate.run(lambda x: x + 1, (3,) * 100) == (4,) * 100
    assert candidate.run(lambda x: x - 2, (3,) * 100) == (1,) * 100


if __name__ == "__main__":
    main()
