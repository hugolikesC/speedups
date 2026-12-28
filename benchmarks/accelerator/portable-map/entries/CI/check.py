"""Deterministic differential tests for the portable first-batch map."""

from candidate import run


def paint(x):
    if x % 4 == 0:
        return None
    if x % 4 == 1:
        return False
    return x - 5


def verify(items, function):
    calls = []

    def trace(x):
        calls.append(x)
        return function(x)

    answer = run(trace, items)
    expected = tuple(map(function, items))
    assert type(answer) is tuple and len(answer) == len(items)
    for x, y in zip(answer, expected):
        assert type(x) is type(y) and x == y
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    assert all(key in remaining for key in calls)
    return calls


def forbidden(*args):
    raise AssertionError("input comparison or hashing on fallback")


class DifficultType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Difficult(metaclass=DifficultType):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


class OddInt(int):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


def fallback(items):
    trace = []

    def visit(x):
        trace.append(x)
        return None

    result = run(visit, items)
    assert type(result) is tuple and result == (None,) * len(items)
    assert len(trace) == len(items)
    assert all(x is y for x, y in zip(trace, items))


def failure(items, bad, error):
    seen = []

    def visit(x):
        seen.append(x)
        if x == bad:
            raise error
        return x

    try:
        run(visit, items)
    except Exception as exc:
        if isinstance(error, StopIteration):
            assert type(exc) is RuntimeError
        else:
            assert exc is error
    else:
        raise AssertionError("missing callback exception")
    assert seen[-1] == bad and seen.count(bad) == 1


def main():
    assert run(paint, ()) == ()
    assert run(paint, (0, 1, 2, 3, 1)) == (None, False, -3, -2, False)
    for n in (0, 1, 63, 64, 79, 80, 1023, 1024, 1025):
        verify(tuple(i % 3 for i in range(n)), paint)
    assert verify((7,) * 4099, paint) == [7]

    cold = tuple(range(10240))
    hot = (-1, -2, 0, 1, 2 ** 200, -(2 ** 200)) * 1800
    verify(cold + hot, paint)
    verify(hot + cold, paint)
    verify(tuple(str(i % 97) for i in cold), str.upper)
    verify(tuple(bytes([i % 73]) for i in cold), bytes.hex)

    # Promotion, aligned replay, an all-hit block and a miss after many hits.
    a = cold[:1024]
    frames = a + a + a[::-1] + a + a[:-1] + (-5,)
    assert verify(frames, paint) == list(a) + [-5]
    assert verify(frames, lambda x: x + 1) == list(a) + [-5]
    changing = []
    for i in range(14):
        changing.extend(([-1, -2] + list(range(i * 510, (i + 1) * 510))) * 2)
    verify(tuple(changing), paint)

    for bad in (False, True, 1.0, {}, [], Difficult(), OddInt(1), b"1", "1"):
        fallback((1,) * 8193 + (bad,))
        fallback((bad,) * 120 + (1,))
    fallback((True, False) * 64)
    fallback((1.5,) * 130)
    fallback((OddInt(7),) * 128)
    fallback((Difficult(),) * 128)
    fallback((b"a",) * 129 + ("a",))

    for error in (StopIteration, KeyError, ValueError):
        failure((2, 1, 3), 1, error("tiny"))
        failure((1,) * 90, 1, error("uniform"))
        failure(cold, 77, error("new"))
        failure((0, 1, 2) * 300, 1, error("repeated"))
        failure(frames, -5, error("tail"))
    print("Portable map checks passed")


if __name__ == "__main__":
    main()
