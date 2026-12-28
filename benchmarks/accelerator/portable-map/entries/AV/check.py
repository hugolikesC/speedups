"""Differential checks for the one-batch mapper."""

from candidate import run


def exact(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b


def verify(items, function):
    calls = []

    def record(item):
        calls.append(item)
        return function(item)

    exact(run(record, items), tuple(map(function, items)))
    # Calls must follow real positions, with first occurrences in input order.
    remaining = iter(items)
    assert all(key in remaining for key in calls)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    return calls


def forbidden(*args):
    raise AssertionError("unexpected key operation")


class Guard(type):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class Hostile(metaclass=Guard):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class SpecialInt(int, metaclass=Guard):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def every_position(items):
    seen = []

    def record(x):
        seen.append(x)
        return type(x).__name__

    exact(run(record, items), tuple(type(x).__name__ for x in items))
    assert len(seen) == len(items) and all(x is y for x, y in zip(seen, items))


def errors(items):
    for error in (ValueError("bad entry"), KeyError(99), StopIteration("stop")):
        def fail(x):
            if x == 99:
                raise error
            if x == 100:
                raise AssertionError("continued past a failing position")
            return x

        try:
            run(fail, items)
        except (ValueError, KeyError, RuntimeError) as caught:
            if type(error) is StopIteration:
                assert type(caught) is RuntimeError
            else:
                assert caught is error
        else:
            raise AssertionError("callback failure disappeared")


def main():
    exact(run(forbidden, ()), ())
    exact(run(lambda x: 3 * x - 2, (-2, 1, 0, 1)), (-8, 1, -2, 1))
    table = (None, False, 0, b"blue")
    keys = (2, 0, 1, 2, 3) * 800
    exact(run(table.__getitem__, keys), (0, None, False, 0, b"blue") * 800)
    assert verify(keys, table.__getitem__) == [2, 0, 1, 3]
    verify(keys, lambda x: x + 11)
    verify(keys, lambda x: x - 11)

    changing = tuple(range(-5300, 5300))
    hot = tuple(i % 29 - 10 for i in range(9231))
    for items in (changing + hot, hot + changing, changing + hot + changing):
        verify(items, lambda x: x * x - 3 * x)
    verify((-1, -2, 1 << 500, -(1 << 501)) * 400, lambda x: -x)
    verify(tuple(g * 512 + i % 512 for g in range(7) for i in range(1024)),
           lambda x: x + 1)

    first = tuple(i % 13 for i in range(1024))
    partial = first[:950] + (71,) * 74
    verify(first + partial * 2 + first + (71,) * 201, lambda x: x)
    verify(tuple("part-" + "x" * 250 + str(i % 17) for i in range(2200)), str.upper)
    verify(tuple(("aisle-%d" % (i % 19)).encode("ascii") for i in range(3000)),
           bytes.upper)
    verify(("label",) * 8301, len)

    for item in (True, 1.0, SpecialInt(1), Hostile(), {"line": 2}, b"tag", "tag"):
        every_position((1,) * 8200 + (item,))
        if type(item) is not bytes and type(item) is not str:
            every_position((item,) * 97)
    every_position((False, 0, "a", b"a", Hostile(), {}, 0.0) * 70)

    errors((99, 100))
    errors(tuple(range(101)))
    errors((99,) * 77)
    errors((0, 1, 99, 100) * 100)
    errors(first + first[:701] + (99, 100) * 80)
    errors((1,) * 1024 + (99, 100, False))
    print("All ordered map checks passed")


if __name__ == "__main__":
    main()
