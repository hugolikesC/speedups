"""Deterministic value, order, eligibility and failure checks."""

from itertools import product

from candidate import run


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected


def verify(items, function):
    calls = []

    def record(x):
        calls.append(x)
        return function(x)

    result = run(record, items)
    same(result, tuple(map(function, items)))

    # A constant job can skip block assembly, including across boundaries.
    if len(items) < 6:
        expected = items
    elif all(x == items[0] for x in items):
        expected = items[:1]
    else:
        expected = []
        for start in range(0, len(items), 4096):
            seen = set()
            for x in items[start:start + 4096]:
                if x not in seen:
                    seen.add(x)
                    expected.append(x)
    assert len(calls) == len(expected)
    assert all(a is b for a, b in zip(calls, expected))
    return result


def forbidden(*args):
    raise AssertionError("unexpected key operation")


class StrictType(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Token(metaclass=StrictType):
    __slots__ = ()
    __eq__ = __ne__ = __hash__ = __lt__ = __bool__ = forbidden


class Code(int, metaclass=StrictType):
    __eq__ = __ne__ = __hash__ = forbidden


class Label(str):
    __eq__ = __ne__ = __hash__ = forbidden


class Tag(bytes):
    __eq__ = __ne__ = __hash__ = forbidden


def direct_only(items):
    calls = []

    def record(x):
        calls.append(x)
        return type(x).__name__

    same(run(record, items), tuple(type(x).__name__ for x in items))
    assert len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))


def isolation():
    # Equal labels are rebuilt, and the same unhashable callback runs twice.
    calls = []
    marker = Token()

    class Convert:
        __hash__ = None

        def __call__(self, key):
            calls.append(key)
            return marker

    convert = Convert()
    labels = tuple(f"bin-{i % 3}" for i in range(137))
    for _ in range(2):
        calls.clear()
        reply = run(convert, labels)
        assert calls == ["bin-0", "bin-1", "bin-2"]
        assert len(reply) == len(labels) and all(x is marker for x in reply)


def failures(items, stop, expected_prefix):
    for error in (ValueError("missing"), KeyError("absent"), StopIteration("stop")):
        calls = []

        def fail(x):
            calls.append(x)
            if x == stop:
                raise error
            return x

        try:
            run(fail, items)
        except RuntimeError as raised:
            assert isinstance(error, StopIteration) and raised.__cause__ is error
        except (ValueError, KeyError) as raised:
            assert raised is error
        else:
            raise AssertionError("callback failure was swallowed")
        same(tuple(calls), expected_prefix)


def main():
    same(run(forbidden, ()), ())
    same(run(str.upper, ("fern",)), ("FERN",))
    same(run(len, (b"ab", b"")), (2, 0))
    answers = (False, 0, None, b"bin", "box", (3, None))
    lookup = answers.__getitem__
    same(run(lookup, (2, 1, 0, 2, 3, 5, 4)),
         (None, 0, False, None, b"bin", (3, None), "box"))
    isolation()
    for n in range(7):
        for items in product(range(3), repeat=n):
            verify(items, lookup)

    for width in (1, 2, 3, 5, 8, 63, 64, 65):
        cycle = tuple(range(width))
        repeated = (cycle * (130 // width + 1))[:130]
        verify(repeated, str)
        verify(repeated[:-1] + (92,), str)
        verify(repeated[:77] + (92,) + repeated[78:], str)
    verify((1, 2, 1, 3) * 20, str)
    verify((3, 4, 4, 5) * 20, lookup)
    verify((-1, -2, 1, 2**61, 0, 2**61 - 1) * 17, str)

    for n in (15, 16, 17, 4095, 4096, 4097, 8192, 8193):
        verify(tuple(range(n)), str)
        verify((7,) * n, str)
    verify((7,) * 4095 + (8,) + (7,) * 4097, str)
    sweep = tuple(f"item-{i}" for i in range(4407))
    hot = ("tray", "tie", "tape") * 2311
    first = verify(sweep + hot, str.upper)
    verify(hot + sweep, len)
    verify(tuple(x.encode() for x in hot + sweep + hot), bytes.upper)
    verify(sweep + hot, len)
    same(first, tuple(x.upper() for x in sweep + hot))

    for value in (True, 1.0, {}, [], Token(), Code(7), Label("a"), Tag(b"b")):
        direct_only((value,) * 16)
        direct_only((7,) * 8193 + (value,))
    direct_only((0, False, 1.0, True, 1, "one", b"one", None) * 3)
    direct_only(("a",) * 1024 + (Tag(b"a"),))
    direct_only((b"one",) * 1024 + ("one",))
    direct_only((0.0, -0.0, float("nan")) * 5)

    failures((8,), 8, (8,))
    failures((1, 8), 8, (1, 8))
    failures((2, 2, 8, 9), 8, (2, 2, 8))
    failures((8,) * 16, 8, (8,))
    failures(tuple(range(20)), 8, tuple(range(9)))
    failures((1, 2, 1, 8, 9, 2), 8, (1, 2, 8))
    failures((2, 5, 8) * 100, 8, (2, 5, 8))
    failures((3,) * 4096 + (8, 9), 8, (3, 8))
    failures((1, 1, 1, 8, 9, None), 8, (1, 1, 1, 8))
    verify((3, 8, 3, 8, 3, 8), str)
    print("Passed value, order, isolation, type gate and exception checks.")


if __name__ == "__main__":
    main()
