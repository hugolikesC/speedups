"""Differential checks and observations of callback order."""

import sys

import candidate


def exact(got, want):
    assert type(got) is type(want)
    if type(want) is tuple:
        assert len(got) == len(want)
        for a, b in zip(got, want):
            exact(a, b)
    else:
        assert got == want


def tile(number):
    if number % 7 == 0:
        return None
    if number % 7 == 1:
        return False
    return (number, number * number)


def check(function, items):
    calls = []

    def observed(x):
        calls.append(x)
        return function(x)

    expected = tuple(function(x) for x in items)
    got = candidate.run(observed, items)
    exact(got, expected)
    # Calls must be a subsequence and first visits must be in input order.
    cursor = iter(items)
    assert all(key in cursor for key in calls)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    return calls


def forbidden(*args):
    raise AssertionError("input was compared or hashed")


class GuardMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Guard(metaclass=GuardMeta):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


class SubInt(int):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


class SubText(str):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


class SubBytes(bytes):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


def once_each(items):
    calls = []

    def record(item):
        calls.append(item)
        return False

    exact(candidate.run(record, items), (False,) * len(items))
    assert len(calls) == len(items)
    assert all(x is y for x, y in zip(calls, items))


def errors(items, problem):
    calls = []

    def fail(x):
        calls.append(x)
        if x == -99:
            raise problem("unavailable")
        return x

    expected = RuntimeError if problem is StopIteration else problem
    try:
        candidate.run(fail, items)
    except Exception as exc:
        assert type(exc) is expected
    else:
        raise AssertionError("missing exception")
    assert calls[-1] == -99 and calls.count(-99) == 1


def main():
    exact(candidate.run(tile, ()), ())
    exact(candidate.run(tile, (2, 1, 0, -3, 2)), ((2, 4), False, None, (-3, 9), (2, 4)))
    for n in (1, 127, 128, 129, 1023, 1024, 1025, 2048, 2049):
        check(tile, tuple((i * 5) % 11 for i in range(n)))
    check(tile, tuple(range(1024)) + (-1,))
    assert check(tile, (0,) * 9107) == [0]

    cold = tuple(range(9203))
    bursts = tuple(i % 9 for i in range(53) for _ in range(1 + (i * 173) % 593))
    check(tile, cold + bursts + cold[::-1])
    check(tile, bursts + cold + bursts[::-1])
    # New groups force replacement of the bounded table several times.
    rotation = []
    for i in range(12):
        keys = tuple(range(i * 739, (i + 1) * 739))
        rotation.extend(keys + keys[:285])
    check(tile, tuple(rotation))
    collide = tuple(i * sys.hash_info.modulus + 7 for i in range(31))
    check(tile, (collide + (-1, -2, 2 ** 350)) * 99)

    names = tuple("aisle " + str(i % 53) for i in range(1024))
    board = names * 3 + names[::-1] + names[:1]
    calls = check(str.upper, board)
    assert len(calls) == 53
    assert check(str.upper, board) == calls
    check(lambda name: name + "!", board)
    raw = tuple(x.encode("ascii") for x in board)
    check(bytes.upper, raw)
    check(lambda x: (None, False, x), raw[::-1])

    for odd in (True, False, 1.0, -0.0, {}, [], Guard(), SubInt(1),
                SubText("tile"), SubBytes(b"tile")):
        once_each((odd,) * 150)
        once_each((1,) * 2111 + (odd,) + (1,) * 31)
    once_each(("x",) * 150 + (SubText("x"),))
    once_each((b"x",) * 150 + (SubBytes(b"x"),))
    once_each((1, True, 1.0, "one", b"one", Guard(), {}) * 200)

    for problem in (StopIteration, KeyError, ValueError):
        errors((1, -99, 3), problem)
        errors((-99,) * 223, problem)
        errors((7,) * 2000 + (-99,) * 400, problem)
        errors((4, True) * 160 + (-99,), problem)
        errors(tuple(range(150)) + (-99, 1), problem)
    print("All checks passed.")


if __name__ == "__main__":
    main()
