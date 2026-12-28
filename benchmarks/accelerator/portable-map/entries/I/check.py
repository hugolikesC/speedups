"""Check values, types, callback order and the boundary for safe reuse."""
from candidate import run


def forbidden(*args):
    raise AssertionError("Unexpected operation on a mixed or unsupported item")


class GuardedType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Guarded(metaclass=GuardedType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = __bool__ = forbidden


class GuardedInt(int, metaclass=GuardedType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class GuardedStr(str):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class GuardedBytes(bytes):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for x, y in zip(actual, expected):
            exact(x, y)
    else:
        assert actual == expected


def value(x):
    if type(x) is int:
        if x == 0:
            return None
        if x == 1:
            return False
        return x * x - 4
    return (x[::-1], len(x))


def supported(items, reuse=False):
    calls = []

    def observe(x):
        calls.append(x)
        return value(x)

    expected = tuple(map(value, items))
    exact(run(observe, items), expected)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    # The calls must be a subsequence, with no invented arguments.
    pos = 0
    for x in calls:
        pos = items.index(x, pos) + 1
    if reuse:
        assert len(calls) < len(items)


def fallback(items):
    calls = []

    def observe(x):
        calls.append(x)
        return type(x) is int

    expected = tuple(type(x) is int for x in items)
    exact(run(observe, items), expected)
    assert len(calls) == len(items)
    assert all(x is y for x, y in zip(calls, items))


def errors(items, bad, error):
    seen = []

    def fail(x):
        seen.append(x)
        if x == bad:
            raise error
        return None

    try:
        run(fail, items)
    except Exception as exc:
        if isinstance(error, StopIteration):
            assert type(exc) is RuntimeError
        else:
            assert exc is error
    else:
        raise AssertionError("An exception was lost")
    assert seen[-1] == bad and seen.count(bad) == 1


def main():
    exact(run(value, ()), ())
    exact(run(value, (3, 0, 2, 1, -3)), (5, None, 0, False, 5))
    for n in (1, 31, 32, 33, 511, 512, 513, 1025):
        supported((1,) * n, n >= 32)
        supported(tuple(range(n)))
    cold = tuple(range(4900))
    hot = tuple(i % 13 - 6 for i in range(5803))
    supported(cold + hot, True)
    supported(hot + cold, True)
    supported(tuple("café %d" % (i % 37) for i in range(2300)), True)
    supported(tuple(bytes((65 + i * i % 19,)) for i in range(2401)), True)
    supported((0, 1, 2, -1, -2, 10**175, -(1 << 710)) * 400, True)
    supported(tuple(range(2048)) * 5 + tuple(range(17)), True)
    supported(tuple(range(701)) * 4, True)
    # An early duplicate is followed by a different tail in each block.
    churn = tuple(1000 * b + max(0, i - 1) for b in range(12) for i in range(512))
    supported(churn, True)
    supported((8,) + (1,) * 255 + (9,) + (1,) * 255)

    for odd in (False, 1.0, None, {}, Guarded(), GuardedInt(1)):
        fallback((1,) * 8201 + (odd,))
        fallback((odd,) * 600)
    fallback(("abc",) * 1100 + (GuardedStr("abc"),))
    fallback((b"abc",) * 1100 + (GuardedBytes(b"abc"),))
    fallback(("a", b"a", True, 1, 1.0, float("nan"), {}, Guarded()) * 80)
    fallback((True, False) * 40)

    partial = (1, 2, 3, 4) * 128 + (1, 2, 8, 9) * 128
    for exc in (StopIteration("halt"), KeyError("missing"), ValueError("bad")):
        errors(partial, 8, exc)
    errors((3, 4, 5), 4, StopIteration())
    errors(tuple(range(520)), 419, StopIteration())
    errors((1,) * 600 + (False,), 1, StopIteration())

    # Both jobs must independently execute the same callback.
    trace = []

    def visit(x):
        trace.append(x)
        return x + 1

    exact(run(visit, hot), tuple(x + 1 for x in hot))
    trace.clear()
    exact(run(visit, hot), tuple(x + 1 for x in hot))
    assert trace
    exact(run(lambda x: 0, hot), (0,) * len(hot))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for this check")
    main()
