"""Deterministic differential and dispatch checks."""

import sys

import candidate


def forbidden(*args):
    raise AssertionError("unexpected comparison or hashing")


class GuardedType(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Token(metaclass=GuardedType):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


class Code(int, metaclass=GuardedType):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


def verify(items, function, exact_calls=False):
    expected = tuple(map(function, items))
    calls = []

    def record(x):
        calls.append(x)
        return function(x)

    result = candidate.run(record, items)
    assert type(result) is tuple and len(result) == len(expected)
    for got, want in zip(result, expected):
        assert type(got) is type(want) and got == want
    if exact_calls:
        assert len(calls) == len(items)
        assert all(x is y for x, y in zip(calls, items))
    else:
        assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
        positions = iter(items)
        assert all(key in positions for key in calls)


def errors(items, stop):
    for failure in (ValueError, StopIteration):
        seen = []
        problem = failure("synthetic failure")

        def checked(x):
            seen.append(x)
            if x == stop:
                raise problem
            return x

        try:
            candidate.run(checked, items)
        except RuntimeError:
            assert failure is StopIteration
        except ValueError as caught:
            assert caught is problem
        else:
            raise AssertionError("missing exception")
        assert seen[-1] == stop and seen.count(stop) == 1


def main():
    assert candidate.run(len, ("blue", "ivory", "red", "blue")) == (4, 5, 3, 4)
    verify((), len)
    verify(("court",), len)
    verify((4,) * 2049, lambda x: False)
    verify((b"",) * 32, lambda x: None)
    verify(tuple(range(1024)), lambda x: x * 2)
    verify((3, 0, 1, 2) * 256, lambda x: (0, False, True, None)[x])
    fresh = tuple(range(5200))
    repeated = tuple(i % 19 - 9 for i in range(6200))
    verify(fresh + repeated, lambda x: x * 3 - 1)
    verify(repeated + fresh + repeated, lambda x: (None, False, 0, True)[x % 4])
    # Retain enough hits to keep admitting fresh keys past the cache limit.
    gradual = tuple(600 * block + i % 600 for block in range(10) for i in range(1024))
    verify(gradual + gradual[:1024], lambda x: x // 7)
    modulus = sys.hash_info.modulus
    verify((0, modulus, -modulus, 2 * modulus, -1, -2) * 90, lambda x: x + 7)
    text = tuple("stand-" + str(i % 43) for i in range(2400))
    verify(text, lambda x: x[-3:])
    verify(tuple(x.encode("ascii") for x in text), lambda x: x[2:])
    verify(text, lambda x: x[-3:])
    verify(text, len)

    bad = Token()
    alias = Code(7)
    for items in (
        (7,) * 2048 + (alias,),
        (7,) * 2048 + (True,),
        (7,) * 2048 + (7.0,),
        ("stand",) * 1025 + (b"stand",),
        (True, False) * 36,
        (0.0, -0.0) * 32,
        (alias,) * 48,
        (bad,) * 80,
        ({"index": 2},) * 64,
        (1, True, 1.0, bad, b"x", "x", {}, alias) * 11,
    ):
        verify(items, lambda x: type(x) is int, exact_calls=True)

    errors((0, 1, 2), 1)
    errors((3,) * 90, 3)
    errors((1, 2, 7, 3) * 64, 7)
    errors(fresh, 1030)
    errors((0, 1, 2, 3) * 280 + (77, 5), 77)
    errors((1, 2, 3, 4) * 20 + (6, False), 6)


if __name__ == "__main__":
    main()
