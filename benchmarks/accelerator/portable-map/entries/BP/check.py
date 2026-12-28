"""Differential checks for order, safe reuse, and exception propagation."""

import sys

from candidate import run


def equal(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b


def verify(items, transform, expect_reuse=False):
    calls = []

    def traced(x):
        calls.append(x)
        return transform(x)

    expected = tuple(map(transform, items))
    equal(run(traced, items), expected)
    # Every call consumes a real occurrence in order. A skipped position
    # must already have a value computed from a previous occurrence.
    known = set()
    index = 0
    for x in items:
        if index < len(calls) and calls[index] == x:
            known.add(x)
            index += 1
        else:
            assert x in known
    assert index == len(calls)
    if expect_reuse:
        assert len(calls) < len(items)


class GuardMeta(type):
    def fail(*args):
        raise AssertionError("compared or hashed a type")

    __eq__ = __ne__ = __hash__ = fail


class Guard(metaclass=GuardMeta):
    def fail(*args):
        raise AssertionError("compared or hashed an input")

    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = __le__ = __ge__ = fail


class Number(int):
    __eq__ = __ne__ = __hash__ = Guard.fail


def fallback(items):
    calls = []

    def observe(x):
        calls.append(x)
        return type(x).__name__

    equal(run(observe, items), tuple(type(x).__name__ for x in items))
    assert len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))


def errors(items, bad):
    for error, expected in ((ValueError, ValueError), (StopIteration, RuntimeError)):
        seen = []

        def fail(x):
            seen.append(x)
            if x == bad:
                raise error("rejected value")
            return None

        try:
            run(fail, items)
        except expected as exc:
            assert type(exc) is expected
            assert seen[-1] == bad and seen.count(bad) == 1
        else:
            raise AssertionError("error swallowed")


def check():
    equal(run(abs, ()), ())
    equal(run(abs, (-3, 4, 0, -3)), (3, 4, 0, 3))
    equal(run(lambda x: x + 2, (11,) * 9000), (13,) * 9000)
    equal(run(lambda x: x - 2, (11,) * 9000), (9,) * 9000)
    verify((0, 1, 2, 3) * 151, (None, False, 0, True).__getitem__, True)
    verify(tuple(range(12345)), lambda x: x * x - 5)
    verify(("kit", "stripe", "kit", "abc") * 904, str.upper, True)
    verify((b"kit", b"stripe", b"kit", b"abc") * 2151, bytes.upper, True)
    mod = sys.hash_info.modulus
    verify((0, mod, -mod, mod * 2, -2, -1, 1 << 250) * 77, abs, True)
    verify((0, 0) + tuple(range(1, 300)), str)
    bursts = tuple(-i for i in range(1, 151)
                   for _ in range((i * 37) % 93 + 1))
    distinct = tuple(range(8377))
    verify(distinct + bursts, str, True)
    verify(bursts + distinct, abs, True)
    verify(distinct + bursts + distinct + bursts[::-1], abs, True)
    verify((123,) * 4096 + distinct + (321,) * 4096, str, True)

    guard = Guard()
    fallback((guard,) * 65)
    fallback((1,) * 9000 + (guard,))
    fallback(("x",) * 9000 + (b"x",))
    fallback((1,) * 9000 + (True,))
    fallback((1,) * 9000 + (Number(1),))
    fallback((False, True) * 70)
    fallback((1.0, -0.0, 0.0) * 120)
    fallback((1, {}, guard, Number(2), b"ok", "ok", 3.0, False) * 110)
    errors((1, 2, 3), 3)
    errors((7,) * 100, 7)
    errors((1, 5, 3, 0) * 800, 3)
    errors(distinct + bursts, 3333)
    errors(bursts + distinct, 4444)
    errors((1,) * 100 + (2.5,), 2.5)


if __name__ == "__main__":
    check()
    print("First batch map checks passed.")
