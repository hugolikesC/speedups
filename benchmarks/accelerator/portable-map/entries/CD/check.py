"""Deterministic value, call-order and fallback checks."""

from candidate import run


def verify(items, function):
    calls = []

    def observed(item):
        calls.append(item)
        return function(item)

    expected = tuple(map(function, items))
    actual = run(observed, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want
    # Calls consume a subsequence of positions in first-occurrence order.
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    stream = iter(items)
    for item in calls:
        assert any(key == item for key in stream)


def forbidden(*args):
    raise AssertionError("the direct path inspected an input")


class TrapMeta(type):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Trap(metaclass=TrapMeta):
    __eq__ = __ne__ = __lt__ = __hash__ = __bool__ = forbidden


class Derived(int, metaclass=TrapMeta):
    __eq__ = __ne__ = __lt__ = __hash__ = __bool__ = forbidden


def direct_only(items):
    calls = []

    def observed(item):
        calls.append(item)
        return False

    result = run(observed, items)
    assert type(result) is tuple and len(result) == len(items)
    assert all(value is False for value in result)
    assert len(calls) == len(items)
    assert all(x is y for x, y in zip(calls, items))


def check_error(items, target, error):
    expected = RuntimeError if error is StopIteration else error
    calls = []

    def convert(x):
        calls.append(x)
        if x == target:
            raise error("stop")
        return x + 1

    try:
        run(convert, items)
    except Exception as exc:
        assert type(exc) is expected and calls[-1] == target
    else:
        raise AssertionError("a callback error disappeared")


def main():
    assert run(lambda x: x * x, (-3, 4, -3)) == (9, 16, 9)
    verify((), abs)
    verify((4,), abs)
    verify(("panel", "label", "panel", "cafe"), str.upper)
    verify(("clay", "bronze", "tile") * 200, str.upper)
    verify((b"", b"ab", b"cd", b"\x00") * 100, bytes.hex)
    verify((0, 1, 2) * 400, lambda x: (None, False, 0)[x])
    big = 1 << 280
    verify((-1, -2, big, -big, 0, (1 << 61) - 1) * 100, lambda x: x - 3)

    fresh = tuple(range(10000, 14800))
    repeated = tuple(i % 13 for i in range(5000))
    verify(fresh + repeated, lambda x: 3 * x - 7)
    verify(repeated + fresh, lambda x: x % 15)
    verify(fresh[:2048] * 3, lambda x: x + 5)
    churn = tuple(base + (i % 1024) for base in range(0, 6144, 1024)
                  for i in range(2048))
    verify(churn, lambda x: -x)
    verify(churn, lambda x: x * 3)

    for item in (True, 1.0, {}, [], "1", b"1", Trap(), Derived(1)):
        direct_only((1,) * 8500 + (item,))
        if type(item) is not str and type(item) is not bytes:
            direct_only((item,) * 100)
    direct_only((0, False, 1, True, 1.0, b"x", "x", Trap()) * 90)
    for error in (ValueError, KeyError, StopIteration):
        check_error((1, 2, 3), 2, error)
        check_error(fresh, fresh[-1], error)
        check_error((1, 2, 3) * 100, 2, error)
        check_error((0,) * 2048 + (0, 1, 2) * 100, 1, error)


if __name__ == "__main__":
    main()
