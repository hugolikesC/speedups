"""Differential checks for direct and shared mapping."""

from sys import hash_info

import candidate


def check_values(items, function, expect_reuse=False):
    expected = tuple(map(function, items))
    calls = []

    def observed(item):
        calls.append(item)
        return function(item)

    result = candidate.run(observed, items)
    assert type(result) is tuple and len(result) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(result, expected))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    assert all(item in remaining for item in calls)
    if expect_reuse:
        assert len(calls) < len(items)


def forbidden(*args):
    raise AssertionError("unexpected key operation")


class StrictMeta(type):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


class Hostile(metaclass=StrictMeta):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


class StrictInt(int, metaclass=StrictMeta):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


def check_direct(items):
    calls = []

    def record(item):
        calls.append(item)
        return type(item) is int

    result = candidate.run(record, items)
    assert type(result) is tuple
    assert len(calls) == len(items) == len(result)
    assert all(i is a and b is (type(i) is int) for i, a, b in zip(items, calls, result))


def check_error(prefix, error, tail=(-10,)):
    def transform(item):
        if item == -9:
            raise error
        if item == -10:
            raise AssertionError("continued after a failed callback")
        return item

    try:
        candidate.run(transform, prefix + (-9,) + tail)
    except (ValueError, RuntimeError) as raised:
        if isinstance(error, StopIteration):
            assert type(raised) is RuntimeError
        else:
            assert raised is error
    else:
        raise AssertionError("callback exception was lost")


def main():
    assert candidate.run(forbidden, ()) == ()
    assert candidate.run(lambda n: n * 3, (4, -2, 4)) == (12, -6, 12)
    fresh = tuple(range(6144))
    repeated = tuple(range(-1, -33, -1)) * 192
    for items in (fresh + repeated, repeated + fresh, fresh + repeated + fresh):
        check_values(items, lambda n: n * n - 1, True)
    check_values(tuple(range(9001)), abs)
    check_values(("oak", "pine", "ash", "oak") * 512, str.upper, True)
    check_values((b"x", b"yy", b"", b"aa") * 1024, bytes.hex, True)
    check_values((0, 1, 2, 3) * 65, lambda n: (False, 0, None, "")[n], True)
    collisions = tuple(i * hash_info.modulus for i in range(-6, 6))
    check_values(collisions * 100, lambda n: n + 7, True)
    churn = tuple(n for n in range(5200) for _ in range(4))
    check_values(churn + churn[:250], lambda n: n + 11, True)
    for n in (31, 32, 63, 64, 2047, 2048, 2049, 4095, 4096, 4097):
        check_values((7,) * n, str)

    for other in (False, 1.0, "1", b"1", {"k": 2}, StrictInt(1), Hostile()):
        check_direct((1,) * 9000 + (other,))
    for other in (False, 1.0, {"k": 2}, StrictInt(1), Hostile()):
        check_direct((other,) * 100)
    check_direct((True, False, True) * 100)
    check_direct((1, 1.0, True, StrictInt(1), Hostile(), {}) * 100)
    check_direct(("one",) * 100 + (b"one",))
    check_direct((b"two",) * 100 + ("two",))

    for prefix in ((), fresh, (3,) * 300, fresh + (7,) * 200, (1,) * 2048 + fresh):
        check_error(prefix, StopIteration("early"))
        check_error(prefix, ValueError("bad item"))
    check_error((1,) * 2047, StopIteration(), ())

    calls = []

    def observe(n):
        calls.append(n)
        return False

    for _ in range(2):
        calls.clear()
        assert candidate.run(observe, (5,) * 200) == (False,) * 200
        assert calls == [5]
    print("Portable map checks passed")


if __name__ == "__main__":
    main()
