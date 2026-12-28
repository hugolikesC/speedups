"""Exercise ordered table construction, type boundaries and callback failures."""

from candidate import run


def check(function, items):
    expected = tuple(map(function, items))
    actual = run(function, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for value, target in zip(actual, expected):
        assert type(value) is type(target) and value == target


def display(x):
    if x == -1:
        return None
    if x == -2:
        return False
    return x * x - 4


def ordered(items):
    calls = []

    def recorded(x):
        calls.append(x)
        return display(x)

    result = run(recorded, items)
    assert result == tuple(map(display, items))
    assert tuple(calls) == tuple(dict.fromkeys(items))


class HostileMeta(type):
    def __eq__(self, other):
        raise AssertionError("compared types")

    def __hash__(self):
        raise AssertionError("hashed type")


class Hostile(metaclass=HostileMeta):
    def __eq__(self, other):
        raise AssertionError("compared keys")

    def __lt__(self, other):
        raise AssertionError("sorted keys")

    def __hash__(self):
        raise AssertionError("hashed key")


class PretendInt(int):
    __eq__ = Hostile.__eq__
    __lt__ = Hostile.__lt__
    __hash__ = Hostile.__hash__


def direct_only(items):
    calls = []

    def callback(item):
        calls.append(item)
        return type(item) is int

    reply = run(callback, items)
    assert type(reply) is tuple and len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))
    assert all(type(v) is bool for v in reply)
    assert reply == tuple(type(item) is int for item in items)


def errors(items, failure):
    calls = []

    def callback(item):
        calls.append(item)
        if item == 17:
            raise failure("test failure")
        return item

    try:
        run(callback, items)
    except Exception as error:
        expected = RuntimeError if failure is StopIteration else failure
        assert type(error) is expected
        assert calls[-1] == 17 and calls.count(17) == 1
    else:
        raise AssertionError("lost callback failure")


def main():
    assert run(display, ()) == ()
    assert run(display, (3, -1, 3, 2, -2)) == (5, None, 5, 0, False)
    assert run(str.upper, ("east", "west", "east")) == ("EAST", "WEST", "EAST")
    check(display, (-1, -2, 2, 2**160, -(2**180)) * 900)
    check(str.casefold, ("Main", "NORTH", "café", "Main", "") * 1000)
    check(bytes.upper, (b"", b"west", b"east", b"east", b"gate") * 2049)
    for tail in (-1, -2, 0, 5):
        check(display, (-1, -2, 0, 2) * 256 + (tail,))

    distinct = tuple(range(5300))
    repeats = (-2, -1, 0, 6, 4, 4, 9, 2) * 800
    check(display, distinct + repeats)
    check(display, repeats + distinct)
    check(display, distinct + repeats + distinct[::-1])
    block = distinct[:1024]
    ordered(block + block + block[57:] + block[:57] + (1,))
    ordered((5, 2, -2, -1, 2, 5) * 171)
    groups = [(-1, -1) + tuple(range(i, i + 1022)) for i in range(0, 10220, 1022)]
    ordered(tuple(value for group in groups for value in group))

    hostile = Hostile()
    for mixed in ((True, 1, False, 0), (False,), (1.0,), (1, 1.0), (hostile,),
                  (PretendInt(1),), ({}, [], hostile), ("x", b"x")):
        direct_only(mixed * 24)
    for last in (True, 1.0, {}, hostile, PretendInt(1), "1", b"1"):
        direct_only((1,) * 4096 + (last,))

    for failure in (StopIteration, KeyError, ValueError):
        errors((1, 17, 3), failure)
        errors(tuple(range(30)), failure)
        errors((2, 2, 17, 1) * 12, failure)
        errors((0,) * 1024 + (0, 17, 21), failure)
        errors((True, 1, 17, 4) * 12, failure)
    check(lambda x: x + 1, repeats)
    check(lambda x: x - 1, repeats)
    print("PASS ordered reuse, transitions, capacity, mixed types, errors and fresh calls")


if __name__ == "__main__":
    main()
