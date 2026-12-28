"""Deterministic checks for ordered mapping, safe reuse and error handling."""

import sys

import candidate


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for left, right in zip(actual, expected):
            same(left, right)
    else:
        assert actual == expected


def check_keys(function, items):
    calls = []

    def recorded(x):
        calls.append(x)
        return function(x)

    expected = tuple(function(x) for x in items)
    same(candidate.run(recorded, items), expected)
    # Calls form a subsequence, and the first call for each key is in order.
    remaining = iter(items)
    assert all(key in remaining for key in calls)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    return calls


def forbidden(*args):
    raise AssertionError("unsupported input compared or hashed")


class StrictMeta(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Opaque(metaclass=StrictMeta):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


class SpecialInt(int, metaclass=StrictMeta):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


def check_fallback(items):
    calls = []

    def recorded(x):
        calls.append(x)
        return None

    same(candidate.run(recorded, items), (None,) * len(items))
    assert len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))


def check_errors(items, target):
    for problem in (StopIteration("end"), ValueError("invalid"), KeyError("missing")):
        calls = []

        def convert(x):
            calls.append(x)
            if x == target:
                raise problem
            return x

        try:
            candidate.run(convert, items)
        except Exception as exc:
            if type(problem) is StopIteration:
                assert type(exc) is RuntimeError
            else:
                assert exc is problem
        else:
            raise AssertionError("missing exception")
        assert calls[-1] == target and calls.count(target) == 1


def main():
    same(candidate.run(abs, ()), ())
    same(candidate.run(abs, (-9, 0, 7, -9)), (9, 0, 7, 9))
    same(candidate.run(len, ("one",) * 101), (3,) * 101)

    cold = tuple(range(4096))
    hot = tuple(-1 - i % 23 for i in range(4096))
    tail = tuple(range(5000, 6200))
    calls = check_keys(abs, cold + hot + tail)
    assert tuple(calls) == cold + hot[:23] + tail
    for items in (hot + cold + hot, cold + cold + hot,
                  cold + hot[:1], cold + hot[:31], cold + hot[:32], hot + cold[:1]):
        check_keys(lambda x: None if x % 3 else x * 7, items)
    check_keys(abs, (0, 0, 0) + cold[3:])
    check_keys(lambda x: False if x % 2 else None, hot)
    check_keys(lambda x: x << 100, hot)
    check_keys(lambda x: (x.upper(), len(x)), ("", "box", "ink", "ink", "type") * 151)
    check_keys(lambda x: x[::-1], (b"xy", b"", b"xyz", b"xy") * 128)
    modulus = sys.hash_info.modulus
    check_keys(lambda x: x + 1, (-1, -2, modulus, 0, modulus << 200, -modulus) * 100)

    opaque = Opaque()
    for x in (opaque, SpecialInt(1), True, 1.0, {}, [], "1", b"1"):
        check_fallback((1,) * 9000 + (x,))
        if type(x) is not str and type(x) is not bytes:
            check_fallback((x,) * 100)
    check_fallback((True, 1, False, 0, 1.0, -0.0, 0.0) * 50)
    check_fallback((b"ink",) * 500 + ("ink",) + (b"ink",) * 500)
    check_fallback(("a",) * 500 + (opaque,) + ("a",) * 500)

    check_errors((4, 3, 2), 3)
    check_errors((2,) * 500, 2)
    check_errors(cold, 400)
    check_errors(hot, -7)
    check_errors(cold + hot, 128)
    check_errors(hot + cold, 7)
    check_errors(cold + hot + tail, 5815)


if __name__ == "__main__":
    main()
