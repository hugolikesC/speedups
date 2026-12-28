"""Checks for ordered mapping, whole-batch eligibility and error handling."""

from candidate import run


def forbidden(*args):
    raise AssertionError("comparison or hashing on the direct path")


class Guard(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Object(metaclass=Guard):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


class Text(str, metaclass=Guard):
    __eq__ = __ne__ = __hash__ = forbidden


class Number(int, metaclass=Guard):
    __eq__ = __ne__ = __hash__ = forbidden


def verify(function, items, reuse=False):
    expected = tuple(map(function, items))
    calls = []

    def observe(x):
        calls.append(x)
        return function(x)

    actual = run(observe, items)
    assert type(actual) is tuple and actual == expected
    assert all(type(a) is type(b) for a, b in zip(actual, expected))
    assert len(calls) <= len(items)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    if reuse:
        assert len(calls) < len(items)


def direct_only(items):
    seen = []

    def record(x):
        seen.append(x)
        return None

    result = run(record, items)
    assert type(result) is tuple and result == (None,) * len(items)
    assert len(seen) == len(items)
    assert all(x is y for x, y in zip(seen, items))


def failing(items, bad, error):
    calls = []

    def callback(x):
        calls.append(x)
        if x == bad:
            raise error
        return False

    try:
        run(callback, items)
    except RuntimeError:
        assert type(error) is StopIteration
    except ValueError as raised:
        assert raised is error
    else:
        raise AssertionError("missing error")
    assert calls[-1] == bad and calls.count(bad) == 1


def main():
    assert run(forbidden, ()) == ()
    assert run(abs, (-3,)) == (3,)
    assert run(abs, (-2, 0, 2, -2)) == (2, 0, 2, 2)
    assert run(str.upper, ("red", "Blue", "red")) == ("RED", "BLUE", "RED")

    unique = tuple(range(4096))
    repeated = (-2, -1, 0, 1, 2, 1 << 160, -(1 << 160)) * 1024
    for traffic in (unique + repeated, repeated + unique, repeated + unique + repeated):
        verify(lambda x: (None, False, 0, x)[x % 4], traffic, True)
    verify(str.swapcase, ("Cup", "", "stand", "Cup") * 1100, True)
    verify(bytes.upper, (b"box", b"box", b"label", b"") * 513, True)
    verify(len, ("brass",) * 10000, True)
    verify(abs, (-4,) * 80 + (5,) + (-4,) * 80, True)
    # Several high-diversity blocks with a misleading repeated prefix.
    blocks = tuple(x for j in range(6)
                   for x in ((-1,) * 64 + tuple(range(j * 1984, (j + 1) * 1984))))
    verify(abs, blocks)
    assert run(lambda x: x + 1, repeated) == tuple(x + 1 for x in repeated)
    assert run(lambda x: x - 1, repeated) == tuple(x - 1 for x in repeated)

    for obj in (Object(), Text("box"), Number(1), True, 1.0, {}, []):
        direct_only((obj,) * 150)
        direct_only((1,) * 8193 + (obj,))
    direct_only(("box",) * 99 + (Text("box"),))
    direct_only((b"x",) * 70 + ("x",))
    direct_only((1, True, 1.0, 1, "1", b"1") * 49)

    for items in ((-1,), (0, -1, 5), (-1,) * 160, (1, -1, 2) * 80,
                  unique + (1, -1, 2) * 1500, tuple(range(2500)) + (-1, 5)):
        failing(items, -1, StopIteration("halt"))
        failing(items, -1, ValueError("invalid"))
    print("All batch checks passed.")


if __name__ == "__main__":
    main()
