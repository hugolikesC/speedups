"""Correctness and call-order checks without timing."""

from candidate import run


def convert(x):
    number = x if type(x) is int else len(x)
    if number % 5 == 0:
        return None
    if number % 5 == 1:
        return False
    return (x, number - 7)


def check(items):
    calls = []

    def observed(x):
        calls.append(x)
        return convert(x)

    expected = tuple(map(convert, items))
    result = run(observed, items)
    assert type(result) is tuple and result == expected
    assert all(type(a) is type(b) for a, b in zip(result, expected))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    # Executed calls must form an ordered subsequence of the actual requests.
    remaining = iter(items)
    for called in calls:
        assert called in remaining


def forbidden(*args):
    raise AssertionError("unexpected comparison or hashing")


class HostileMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Hostile(metaclass=HostileMeta):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


class Derived(int):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


def direct_only(items):
    calls = []

    def record(x):
        calls.append(x)
        return None

    result = run(record, items)
    assert type(result) is tuple and result == (None,) * len(items)
    assert len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))


def check_errors(items, error):
    seen = []

    def fail(x):
        seen.append(x)
        if x == -15:
            raise error("callback failure")
        return x

    try:
        run(fail, items)
    except Exception as exc:
        assert type(exc) is (RuntimeError if error is StopIteration else error)
        assert seen[-1] == -15 and seen.count(-15) == 1
    else:
        raise AssertionError("missing callback error")


def main():
    assert run(lambda x: 2 * x + 1, (3, -2, 3, 0)) == (7, -3, 7, 1)
    calls = []
    block = (7, 7, -2, 7, -1) * 120
    assert run(lambda x: calls.append(x) or x, block) == block
    assert calls == [7, -2, -1]
    check(())
    check((2,))
    # -1 and -2 share an integer hash on CPython.
    repeated = (-1, -2, 0, 1, 2**150, -(2**150), 5, 6) * 256
    distinct = tuple(range(4000, 8096))
    check(distinct)
    check(tuple(range(9001)))
    check(distinct + repeated * 3 + (17,))
    check(repeated * 3 + distinct)
    check(repeated + distinct + repeated[::-1] + repeated + (2, 1, 0))
    check((7,) * 8193)
    check(tuple(str(x % 23) for x in range(8201)))
    check((b"", b"p", b"wide", b"xy", b"longer") * 1000)
    check(("a", "b", "cc", "", "grid", "paper") * 64)
    for n in (31, 32, 33, 2047, 2048, 2049, 4095, 4096, 4097):
        check(tuple(i % 7 for i in range(n)))
    # Repeated sample positions alone are a poor reason to cache a block.
    check(tuple(0 if i % 8 == 0 else i for i in range(2048)))

    for bad in (True, 1.0, {}, Derived(1), Hostile(), b"1", "1"):
        direct_only((1,) * 8300 + (bad,))
    direct_only((True, False) * 50)
    direct_only((Hostile(),) * 72)
    direct_only((Derived(2),) * 90)
    direct_only((1.5, -0.0, float("nan")) * 32)
    direct_only(({}, [], 1, True, 1.0, b"text", "text", Hostile()) * 100)

    for error in (StopIteration, ValueError, KeyError):
        check_errors((2, -15, 7), error)
        check_errors(distinct + (-15,), error)
        check_errors((4, -15, 3) * 100, error)
        check_errors(distinct + (-15,) * 2048, error)
        check_errors((-15,) + distinct[1:] + repeated, error)
        check_errors(repeated * 2 + (8, -15, 3), error)

    assert run(lambda x: None, repeated) == (None,) * len(repeated)
    assert all(value is False for value in run(lambda x: False, repeated))
    check(repeated)


if __name__ == "__main__":
    main()
