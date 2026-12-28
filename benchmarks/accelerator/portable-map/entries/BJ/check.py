"""Deterministic checks of order, result types, reuse and error handling."""

from sys import hash_info

from candidate import run


def verify(function, items):
    expected = tuple(map(function, items))
    actual = run(function, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for answer, reference in zip(actual, expected):
        assert type(answer) is type(reference) and answer == reference


def forbidden(*args):
    raise AssertionError("unexpected comparison or hash")


class DifficultType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=DifficultType):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


class SpecialInt(int):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


class SpecialBytes(bytes):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


def verify_direct(items):
    calls = []

    def observe(item):
        calls.append(item)
        return None

    got = run(observe, items)
    assert type(got) is tuple and got == (None,) * len(items)
    assert len(calls) == len(items)
    assert all(x is y for x, y in zip(calls, items))


def expect_error(items, bad, error):
    calls = []

    def evaluate(x):
        calls.append(x)
        if x == bad:
            raise error("test")
        return x

    expected = RuntimeError if error is StopIteration else error
    try:
        run(evaluate, items)
    except expected:
        assert calls[-1] == bad
    else:
        raise AssertionError("missing callback failure")


def check():
    assert run(forbidden, ()) == ()
    assert run(len, (b"one",)) == (3,)
    assert run(len, (b"x", b"x")) == (1, 1)
    assert run(len, (b"a", b"", b"bb")) == (1, 0, 2)
    assert run(abs, (-8, 2, -8, -4)) == (8, 2, 8, 4)

    answers = {b"a": None, b"b": False, b"c": 0, b"d": ()}
    row = (b"a", b"b", b"c") * 60 + (b"d", b"a")
    calls = []

    def record(key):
        calls.append(key)
        return answers[key]

    for _ in range(2):
        calls.clear()
        got = run(record, row)
        assert type(got) is tuple and got == (None, False, 0) * 60 + ((), None)
        assert got[1] is False and type(got[2]) is int
        assert calls == [b"a", b"b", b"c", b"d"]

    for size in (2, 3, 4, 9, 10, 127, 128, 129, 2047, 2048, 2049):
        verify(len, (b"tile",) * size)
        verify(answers.get, tuple(row[i % len(row)] for i in range(size)))
        verify(str.upper, tuple("café" if i % 3 else "oak" for i in range(size)))

    sweep = tuple(i.to_bytes(2, "big") for i in range(6144))
    hot = tuple(bytes((i % 8,)) for i in range(6144))
    drift = tuple(bytes((i % 11,)) for i in range(2500))
    verify(bytes.hex, sweep + hot + drift)
    verify(bytes.hex, hot + drift + sweep)
    verify(abs, tuple(i * hash_info.modulus for i in range(-10, 11)) * 50)
    verify(str, tuple(range(-5000, 5001)) + ((1 << 270) + 7,) * 1024)
    verify(abs, tuple(range(2048)) * 3 + tuple(range(2048, 4096)) * 2)

    opaque = Opaque()
    for data in ((True,) * 40, (1, True), (1, 1.0) * 32, (opaque,) * 16,
                 (SpecialInt(3),) * 12, (b"x", SpecialBytes(b"x")),
                 (0,) * 9000 + (opaque,), (1,) * 10 + (SpecialInt(1),),
                 ([], {}, 0.0, False, opaque), (b"a", "a", 2) * 30):
        verify_direct(data)

    for error in (StopIteration, ValueError, KeyError):
        expect_error((2,), 2, error)
        expect_error((1, 2), 2, error)
        expect_error((1, 2, 3, 4), 3, error)
        expect_error((2,) * 80, 2, error)
        expect_error(tuple(range(500)), 182, error)
        expect_error((1, 2) * 100 + (3, 4), 2, error)
        expect_error((1, 2) * 100 + (3, 4), 3, error)
        expect_error((1, 2) * 1024 + (2, 3, 1), 3, error)
    print("Portable map checks passed")


if __name__ == "__main__":
    check()
