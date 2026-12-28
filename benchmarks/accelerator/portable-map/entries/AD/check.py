"""Value, call order, isolation and failure checks for the bounded map."""

from sys import hash_info

from candidate import run


def _points(x):
    if x % 7 == 0:
        return None
    if x % 7 == 1:
        return False
    if x % 7 == 2:
        return 0
    return 3 * x - 2


def _check(items, transform):
    calls = []

    def observe(x):
        calls.append(x)
        return transform(x)

    expected = tuple(map(transform, items))
    actual = run(observe, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for value, reference in zip(actual, expected):
        assert type(value) is type(reference) and value == reference
    # The calls form a subsequence, with all distinct values in encounter order.
    remaining = iter(items)
    for x in calls:
        assert x in remaining
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))


def _forbidden(*args):
    raise AssertionError("comparison or hashing of an unsupported key")


class _Meta(type):
    __eq__ = __ne__ = __hash__ = _forbidden


class _Hostile(metaclass=_Meta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = _forbidden


class _SubInt(int):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = _forbidden


def _fallback(items):
    calls = []

    def observe(x):
        calls.append(x)
        return False

    got = run(observe, items)
    assert type(got) is tuple and len(got) == len(items) == len(calls)
    assert all(y is False for y in got)
    assert all(x is y for x, y in zip(items, calls))


def _failure(items, target, error):
    calls = []

    def fail(x):
        calls.append(x)
        if x == target:
            raise error("halt")
        return x

    try:
        run(fail, items)
    except Exception as exc:
        assert type(exc) is (RuntimeError if error is StopIteration else error)
        assert calls[-1] == target and calls.count(target) == 1
    else:
        raise AssertionError("callback error was lost")


def main():
    assert run(_points, ()) == ()
    assert run(_points, (3, 2, 1, 0, 3, -3)) == (7, 0, False, None, 7, -11)
    _check((1,), _points)
    _check(tuple(range(7)) * 31, _points)
    _check((3,) * 9301, _points)
    _check(tuple(f"zone {i % 25}" for i in range(6205)), str.upper)
    _check(tuple(b"row %03d" % (i % 97) for i in range(5000)), bytes.upper)

    distinct = tuple((i << 72) + 5 for i in range(4620))
    repeated = tuple((i % 37) - 18 for i in range(6700))
    _check(distinct + repeated, _points)
    _check(repeated + distinct, _points)
    rotating = tuple(((j * 1000 + i % 825) << 18) for j in range(6) for i in range(2048))
    _check(rotating, _points)
    _check(tuple(i * hash_info.modulus for i in range(-12, 13)) * 31, _points)
    _check((-1, -2, 0, hash_info.modulus) * 160, _points)

    hostile = _Hostile()
    for item in (hostile, _SubInt(2), True, 1.0, {}, [1], None):
        _fallback((item,) * 35)
        _fallback((2,) * 4100 + (item, 2, 2))
    _fallback((b"lane",) * 3000 + ("lane",))
    _fallback((1, True, 1.0, _SubInt(1), hostile, {}) * 16)

    first = (3, 1, 4) * 100 + (1,) * 1748
    next_block = (3, 1, 4, 7) * 512
    _check(first + next_block + next_block, _points)
    for error in (StopIteration, KeyError, ArithmeticError):
        _failure((1, 2, 3), 2, error)
        _failure((8,) * 200, 8, error)
        _failure(tuple(range(500)), 117, error)
        _failure(first + next_block, 7, error)
    saved = run(_points, first)
    assert run(lambda x: -x, first) == tuple(-x for x in first)
    assert saved == run(_points, first) == tuple(map(_points, first))


if __name__ == "__main__":
    main()
