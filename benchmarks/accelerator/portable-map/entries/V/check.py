"""Deterministic checks of order, exact types, failures and cache boundaries."""

from sys import hash_info

from candidate import run


def number(x):
    if x % 7 == 0:
        return None
    if x % 7 == 1:
        return False
    return 3 * x - 6


def equivalent(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for left, right in zip(actual, expected):
        assert type(left) is type(right) and left == right


def homogeneous(function, items):
    calls = []

    def observed(value):
        calls.append(value)
        return function(value)

    expected = tuple(function(value) for value in items)
    equivalent(run(observed, items), expected)
    # Calls form a subsequence, and each distinct value first appears in order.
    positions = iter(items)
    assert all(value in positions for value in calls)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))


def forbidden(*args):
    raise AssertionError("key operation on an unsupported input")


class HostileMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Hostile(metaclass=HostileMeta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class Text(str):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class Integer(int):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def every_position(items):
    calls = []

    def observe(value):
        calls.append(value)
        return False

    equivalent(run(observe, items), (False,) * len(items))
    assert len(calls) == len(items)
    assert all(x is y for x, y in zip(items, calls))


def raises(items, bad, error):
    calls = []

    def partial(x):
        calls.append(x)
        if x == bad:
            raise error
        return x

    try:
        run(partial, items)
    except Exception as caught:
        if isinstance(error, StopIteration):
            assert type(caught) is RuntimeError
        else:
            assert caught is error
        assert calls[-1] == bad and calls.count(bad) == 1
    else:
        raise AssertionError("callback exception lost")


def main():
    equivalent(run(number, ()), ())
    equivalent(run(number, (3, 0, 1, 2, -1)), (3, None, False, 0, -9))
    equivalent(run(str.upper, ("blue",) * 3000), ("BLUE",) * 3000)
    equivalent(run(str.lower, ("blue",) * 3000), ("blue",) * 3000)

    fresh = tuple(range(4103))
    repeat = (-3, 7, 1, 0, 12, 2) * 820
    homogeneous(number, fresh + repeat + fresh[::-1])
    homogeneous(number, repeat + fresh + repeat)
    homogeneous(number, tuple(i * hash_info.modulus for i in range(-12, 13)) * 50)
    homogeneous(number, ((1 << 503) - 13,) * 2080)
    words = tuple("paint " + str(i) for i in fresh)
    long = tuple("α" * 300 + str(i % 9) for i in range(2100))
    homogeneous(str.upper, words + long + words[::2])
    homogeneous(bytes.lower, tuple(x.encode() for x in long + words))
    homogeneous(len, tuple("x" * 400 + str(i // 1024) for i in range(3500)))

    # Fill the lookup, then exercise a new run, a hit prefix and fresh keys.
    full = tuple(base + j % 512 for base in range(0, 4096, 512) for j in range(1024))
    tail = tuple(range(133)) + (4021, 9999, 4096) * 400
    homogeneous(number, full + (-150,) * 1024 + tail)
    homogeneous(number, full + tuple(range(20000, 22048)))

    every_position((0, 1, True, False, 1.0, 0.0, -0.0) * 20)
    every_position((True, False) * 100)
    every_position((1.5,) * 100)
    every_position(({}, Hostile(), [], b"x", "x") * 20)
    every_position((Hostile(),) * 80)
    for last in (True, 1.0, Hostile(), Integer(1), {}, "1", b"1"):
        every_position((1,) * 4096 + (last,))
    every_position(("same",) * 8192 + (Text("same"),))
    every_position((b"same",) * 512 + ("same",))

    for error in (StopIteration, KeyError, ValueError):
        raises((1, 2, 3), 2, error("tiny"))
        raises((4,) * 2000, 4, error("uniform"))
        raises(fresh, 720, error("fresh"))
        raises((1, 2, 3) * 400, 2, error("grouped"))
        raises(tuple(range(128)) * 8 + tail, 128, error("after hits"))
    print("Portable map checks passed")


if __name__ == "__main__":
    main()
