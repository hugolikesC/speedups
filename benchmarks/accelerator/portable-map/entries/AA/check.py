"""Type, order, error and value checks for a single portable batch."""

import sys

import candidate


def forbidden(*args):
    raise AssertionError("key operation on an unsupported item or its type")


class Guard(type):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


class Opaque(metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


class Number(int, metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


class Text(str, metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


class Blob(bytes, metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


def fallback(items):
    seen = []

    def observe(x):
        assert x is items[len(seen)]
        seen.append(x)
        return None

    reply = candidate.run(observe, items)
    assert len(seen) == len(items)
    assert type(reply) is tuple and reply == (None,) * len(items)


def check(function, items):
    expected = tuple(function(x) for x in items)
    calls = []

    def observe(x):
        calls.append(x)
        return function(x)

    actual = candidate.run(observe, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for value, want in zip(actual, expected):
        assert type(value) is type(want) and value == want
    # The trace is a subsequence of positions, with first occurrences intact.
    remaining = iter(items)
    for x in calls:
        assert x in remaining
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))


def failures(items, bad):
    for kind in (StopIteration, ValueError, LookupError):
        error = kind("stop here")
        calls = []

        def apply(x):
            calls.append(x)
            if x == bad:
                raise error
            return x

        try:
            candidate.run(apply, items)
        except RuntimeError:
            assert kind is StopIteration
        except (ValueError, LookupError) as caught:
            assert caught is error
        else:
            raise AssertionError("callback error was swallowed")
        assert calls[-1] == bad and calls.count(bad) == 1


def main():
    assert candidate.run(abs, ()) == ()
    assert candidate.run(abs, (4, -9, 4, 0)) == (4, 9, 4, 0)
    small = (1, 2, 0) * 40
    assert candidate.run(lambda x: x + 2, small) == (3, 4, 2) * 40
    assert candidate.run(lambda x: -x, small) == (-1, -2, 0) * 40
    check(lambda x: (None, False, 0)[x], small)
    check(str.upper, ("a", "é", "ab", "a", "") * 400)
    check(bytes.lower, (b"AA", b"q", b"", b"AA", b"z") * 457)
    check(abs, (-(1 << 300),) * 1025)
    check(abs, (-1, -2, 0, 3, -2, -1) * 16)
    check(abs, tuple((i % 17 - 5) * sys.hash_info.modulus for i in range(513)))

    ramp = tuple(range(4700))
    stripe = (7, 9, -3, 11, 100, 44, 24) * 785
    check(abs, ramp + stripe)
    check(abs, stripe + ramp)
    check(abs, tuple(range(1024)) * 9)
    check(abs, tuple((batch << 40) + i % 512
                     for batch in range(10) for i in range(1024)))
    for size in (31, 32, 1023, 1024, 1025):
        values = stripe[:size]
        check(abs, values[:19] + (999,) + values[20:])

    fallback((True, False) * 32)
    fallback((1, True, 0, False) * 24)
    fallback((1.5, -0.0, 1.5) * 20)
    fallback(({}, [], {1: 3}, None) * 20)
    fallback((Opaque(),) * 50)
    fallback((Number(3),) * 50)
    fallback((1, 2) * 5000 + (Number(1),))
    fallback((1, 2) * 5000 + (True,))
    fallback((b"x",) * 2048 + (Blob(b"x"),))
    fallback(("x",) * 128 + (Text("x"),))
    fallback(("x",) * 128 + (b"x",))
    fallback((b"",) * 4000 + ({},))
    failures((1, 2, 3), 3)
    failures(tuple(range(70)), 8)
    failures((7, 3, 5, 8) * 60, 5)
    failures((0, 1, 0, 4) * 20 + (9, 0), 9)


if __name__ == "__main__":
    main()
