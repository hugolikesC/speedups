"""Differential, ordering and error checks for the first-batch map."""

from sys import hash_info

import candidate


def forbidden(*args):
    raise AssertionError("unexpected comparison or hashing")


class HostileType(type):
    __eq__ = __hash__ = forbidden


class Hostile(metaclass=HostileType):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


class SpecialInt(int):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


def unsupported(items):
    seen = []

    def classify(x):
        seen.append(x)
        return type(x).__name__

    result = candidate.run(classify, items)
    assert type(result) is tuple and result == tuple(type(x).__name__ for x in items)
    assert len(seen) == len(items)
    assert all(got is expected for got, expected in zip(seen, items))


def check(items, function):
    calls = []

    def record(x):
        calls.append(x)
        return function(x)

    result = candidate.run(record, items)
    expected = tuple(map(function, items))
    assert type(result) is tuple and len(result) == len(expected)
    assert all(type(x) is type(y) and x == y for x, y in zip(result, expected))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    for x in calls:
        assert any(x == y for y in remaining)
    return calls


def failure(items, bad, error):
    seen = []

    def convert(x):
        seen.append(x)
        if x == bad:
            raise error("stop here")
        return x

    try:
        candidate.run(convert, items)
    except Exception as exc:
        assert type(exc) is (RuntimeError if error is StopIteration else error)
        assert seen[-1] == bad and seen.count(bad) == 1
    else:
        raise AssertionError("callback error was lost")


def main():
    assert candidate.run(abs, ()) == ()
    assert candidate.run(abs, (-8, 3, 0, -8)) == (8, 3, 0, 8)
    assert candidate.run(abs, (-1,)) == (1,)

    def status(x):
        return None if x == 3 else False if x == 2 else 0

    rows = (2, 3, 1, 2) * 1024
    assert check(rows, status) == [2, 3, 1]
    assert check(rows, status) == [2, 3, 1]
    check((3,) * 512, status)
    check(("mill", "MILL", "", "oak") * 400, str.upper)
    check((b"a", b"", b"ab", b"\x00") * 1536, bytes.upper)
    m = hash_info.modulus
    check((0, m, 2 * m, -m, -1, -2, 1 << 240) * 80, lambda x: 7 - x)

    cold = tuple(range(4096))
    hot = tuple(9000 + i % 19 for i in range(6144))
    for traffic in (cold + hot, hot + cold, hot + cold + hot,
                    hot + (9002,), hot + (1,)):
        check(traffic, lambda x: x * 3 - 1)

    # Fill the lookup, then introduce keys while keeping some of the old ones.
    churn = tuple(x for start in (0, 1024, 2048, 3072, 3584, 0)
                  for x in tuple(range(start, start + 1024)) * 2)
    check(churn, lambda x: -x)

    for tail in (True, 1.0, "one", b"one", {}, Hostile(), SpecialInt(1)):
        unsupported((1,) * 8200 + (tail,))
    unsupported((Hostile(), Hostile()) * 100)
    unsupported((False, True) * 100)
    unsupported((0.0, -0.0) * 100)
    unsupported((b"x", "x") * 100)
    unsupported((SpecialInt(4),) * 100)
    unsupported(({"a": 1},) * 100)

    for error in (StopIteration, ValueError, KeyError):
        failure((1, 2, 3), 2, error)
        failure((4,) * 100, 4, error)
        failure((1, 2, 3) * 500, 2, error)
        failure(tuple(range(2000)), 1999, error)
        failure(hot + (4, 5, 6) * 200, 5, error)


if __name__ == "__main__":
    main()
