"""Checks for ordered evaluation, sparse observation and type separation."""

from sys import hash_info

from candidate import run


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    actual = run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want


def hand():
    def hour(minutes):
        return minutes // 60

    seen = []

    def heading(value):
        seen.append(value)
        return f"{value:02d}:00"

    assert run(hour, heading, ()) == ()
    assert run(hour, heading, (715,)) == ("11:00",)
    seen.clear()
    actual = run(hour, heading, tuple(range(540, 660)))
    assert actual == ("09:00",) * 60 + ("10:00",) * 60
    assert seen == [9, 10]


def regular():
    calls = []

    def stage(x):
        calls.append(x)
        return x

    period = tuple(range(97))
    data = period * 40 + period[:7]
    assert run(stage, abs, data) == data
    assert calls[:97] == list(period) and len(calls) < len(data)
    calls.clear()
    assert run(stage, len, (b"frame",) * 500) == (5,) * 500
    assert calls == [b"frame"]
    calls.clear()
    unique = tuple(range(10000))
    answer = run(lambda x: x % 127, stage, unique)
    assert answer == tuple(x % 127 for x in unique)
    assert len(calls) < len(unique)

    def post(x):
        return (None, False, 0, x, -x)[x % 5]

    compare(lambda x: x + 7, post, unique)
    compare(lambda x: x // 2, post, unique)
    compare(abs, post, tuple(x // 2 for x in range(20000)))
    compare(abs, post, unique[:350] + (7,) * 315 + unique + period * 3)
    compare(abs, post, (10, 20, 30) * 100 + (10, 19, 30))
    compare(str, len, tuple(x % 13 for x in unique))
    compare(lambda x: bytes((x % 53,)), len, unique)
    for n in (0, 1, 2, 31, 32, 33, 62, 63, 64, 65, 95, 96, 97, 257):
        for p in (1, 2, 3, 29, 31, 32, 33, 41, 65):
            sample = tuple(i % p for i in range(n))
            compare(lambda x: x % 3, post, sample)
            compare(lambda x: x % p, post, unique[:n])


def forbidden(*args):
    raise AssertionError("unsupported value inspected")


class HostileType(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Opaque(metaclass=HostileType):
    __hash__ = __eq__ = __ne__ = __bool__ = __repr__ = __str__ = forbidden


class OddInt(int):
    __hash__ = __eq__ = __ne__ = __int__ = __bool__ = forbidden


class OddText(str):
    __hash__ = __eq__ = __ne__ = __str__ = forbidden


class OddBytes(bytes):
    __hash__ = __eq__ = __ne__ = __bytes__ = forbidden


class Unhashable:
    __hash__ = None
    __eq__ = __ne__ = forbidden


def types_and_collisions():
    values = (1, True, 1.0, 1 + 0j, "1", b"1", OddInt(1), OddText("1"),
              OddBytes(b"1"), Opaque(), Unhashable(), None)

    def tag(value):
        for i, example in enumerate(values):
            if type(value) is type(example):
                return i
        raise AssertionError("unexpected type")

    for first in (1, b"1", "1", Opaque()):
        items = (first,) * 110 + values * 25
        compare(tag, str, items)
        compare(lambda x: x, tag, items)
        compare(items.__getitem__, tag, tuple(range(len(items))))
    result = run(lambda x: x % 3, lambda x: Opaque(), tuple(range(1024)))
    assert len(result) == 1024 and all(type(x) is Opaque for x in result)

    # Neither unsupported input keys nor unsupported intermediate keys can
    # elide a callback. Even equality on these objects would fail the test.
    log = []

    def first(x):
        log.append(0)
        return x

    def second(x):
        log.append(1)
        return False

    repeated = (Opaque(), Unhashable(), OddInt(1), True, 1.0) * 80
    assert run(first, second, repeated) == (False,) * len(repeated)
    assert log == [0, 1] * len(repeated)

    modulus = hash_info.modulus
    colliding = (-1, -2) + tuple(i * modulus for i in range(-11, 12))
    compare(lambda x: x, str, colliding * 31)
    compare(lambda x: colliding[x % len(colliding)], str, tuple(range(1024)))


def fails_at(items, stop, phase, error):
    log = []

    def prepare(x):
        log.append((0, x))
        if x == stop and phase == 0:
            raise error
        return x

    def finish(x):
        log.append((1, x))
        if x == stop and phase == 1:
            raise error
        return x

    try:
        run(prepare, finish, items)
    except Exception as caught:
        if type(error) is StopIteration:
            assert type(caught) is RuntimeError
        else:
            assert caught is error
    else:
        raise AssertionError("lost callback error")
    return log


def failures():
    for n, stop in ((1, 0), (7, 5), (111, 14), (111, 32), (111, 61),
                    (111, 62), (111, 63), (111, 64), (111, 110)):
        for phase in (0, 1):
            for error in (StopIteration(), KeyError("missing"), ValueError("bad")):
                log = fails_at(tuple(range(n)), stop, phase, error)
                assert log == [(i % 2, i // 2) for i in range(stop * 2 + phase + 1)]

    # A late change must defeat a tempting but incomplete period proof.
    stream = (0, 1, 2) * 200 + (9,)
    for phase in (0, 1):
        log = fails_at(stream, 9, phase, KeyError("last"))
        assert log[-1] == (phase, 9)


if __name__ == "__main__":
    hand()
    regular()
    types_and_collisions()
    failures()
    print("PASS ordered callbacks, periodic inputs, shared values, types and errors")
