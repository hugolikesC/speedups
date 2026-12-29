"""Direct comparisons, hostile values and ordered callback failures."""

from sys import hash_info

import candidate


def forbidden(*args):
    raise AssertionError("unexpected operation on an opaque value")


class HostileType(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Opaque(metaclass=HostileType):
    __hash__ = __eq__ = __ne__ = __lt__ = forbidden
    __repr__ = __str__ = __bool__ = __getattribute__ = forbidden


class Unhashable:
    __hash__ = None
    __eq__ = __ne__ = __bool__ = forbidden


class IntChild(int):
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = forbidden


class TextChild(str):
    __hash__ = __eq__ = __ne__ = __lt__ = __str__ = forbidden


class BytesChild(bytes):
    __hash__ = __eq__ = __ne__ = __lt__ = __bytes__ = forbidden


class OpaqueCallback:
    __getattribute__ = __repr__ = __eq__ = __hash__ = __bool__ = forbidden

    def __call__(self, x):
        return x


def identity(x):
    return x


def compare(first, second, items):
    expected = tuple(second(first(x)) for x in items)
    actual = candidate.run(first, second, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for x, y in zip(actual, expected):
        assert type(x) is type(y)
        assert x == y


def examples():
    def size(n):
        return (n + 1023) // 1024

    def display(kib):
        return f"{kib} KiB"

    assert candidate.run(forbidden, forbidden, ()) == ()
    assert candidate.run(size, display, (1025,)) == ("2 KiB",)
    assert candidate.run(size, display, (1, 1024, 0, 1025, 1)) == (
        "1 KiB", "1 KiB", "0 KiB", "2 KiB", "1 KiB")
    compare(size, display, tuple(range(9300)))
    compare(identity, display, tuple(range(9300)))
    compare(lambda x: x if x < 1700 else x % 3, display, tuple(range(8200)))
    compare(lambda x: x % 3 if x < 1700 else x, display, tuple(range(8200)))
    compare(lambda x: x // 2, display, tuple(range(10300)))  # 4096-key rollover
    compare(lambda x: x % 7, display, tuple(range(96)) * 90)
    compare(int, display, ("10", "11", "12") * 3000)
    compare(int, display, (b"10", b"11", b"12") * 3000)

    first_calls, second_calls = [], []

    def first(x):
        first_calls.append(x)
        return x % 5

    outputs = (None, False, 0, "", b"")

    def second(x):
        second_calls.append(x)
        return outputs[x]

    for _ in range(2):
        first_calls.clear()
        second_calls.clear()
        result = candidate.run(first, second, tuple(range(2048)))
        assert first_calls == list(range(2048)) and second_calls == list(range(5))
        assert len(result) == 2048
        for i, value in enumerate(result):
            expected = outputs[i % 5]
            assert type(value) is type(expected) and value == expected
    first_calls.clear()
    second_calls.clear()
    assert candidate.run(first, second, (17,) * 9000) == (0,) * 9000
    assert first_calls == [17] and second_calls == [2]

    m = hash_info.modulus
    collisions = (0, m, 2 * m, -m, -2, -1, 1 << 240)
    compare(identity, lambda x: x + 100, collisions * 750)
    compare(lambda i: collisions[i % len(collisions)], identity, tuple(range(2400)))


def hostile():
    values = (0, 0, "a", "a", b"a", b"a", 1, 1, True, False, 1.0, -0.0,
              IntChild(1), TextChild("a"), BytesChild(b"a"), Opaque(), Unhashable(), None)

    def describe(x):
        t = type(x)
        if t is int or t is bytes or t is str or t is bool:
            return x
        if t is float:
            return x.hex()
        if t is IntChild:
            return "integer child"
        if t is TextChild:
            return "text child"
        if t is BytesChild:
            return "bytes child"
        return 31 if t is Opaque else 32 if t is Unhashable else 33

    compare(identity, describe, values * 120)
    compare(identity, describe, (b"cup",) * 1024 + ("cup",))
    compare(identity, describe, ("cup",) * 1024 + (b"cup",))
    compare(OpaqueCallback(), OpaqueCallback(), tuple(range(128)))
    compare(OpaqueCallback(), OpaqueCallback(), (3, 2, 1) * 250)
    compare(lambda x: values[x % len(values)], describe, tuple(range(2100)))
    for x in values:
        # A misleading constant sample must not authorize a whole-tuple lookup.
        compare(identity, describe, (1,) * 4096 + (x,))
    for x in (Opaque(), Unhashable(), IntChild(1), TextChild("x"), BytesChild(b"x")):
        compare(identity, describe, (x,) * 128)
        results = candidate.run(identity, lambda v: x, (0, 1, 0) * 300)
        assert len(results) == 900 and all(type(v) is type(x) for v in results)

    seen = []

    def opaque_finish(x):
        seen.append(type(x))
        return 9

    assert candidate.run(identity, opaque_finish, (Opaque(),) * 500) == (9,) * 500
    assert len(seen) == 500


def fail_at(items, prefix, failure, at_finish):
    bad = prefix[-1]
    events = []

    def prepare(x):
        events.append(("p", x))
        if not at_finish and x == bad:
            raise failure
        return x

    def finish(x):
        events.append(("f", x))
        if at_finish and x == bad:
            raise failure
        return x

    try:
        candidate.run(prepare, finish, items)
    except Exception as error:
        if type(failure) is StopIteration:
            assert type(error) is RuntimeError
        else:
            assert error is failure
    else:
        raise AssertionError("missing callback exception")
    expected = [(stage, item) for item in prefix for stage in ("p", "f")]
    assert events == (expected if at_finish else expected[:-1])


def errors():
    for error_type in (StopIteration, KeyError, ValueError):
        for at_finish in (True, False):
            for items, prefix in (
                ((9, 8, 7), (9, 8)),
                ((9,) * 256, (9,)),
                ((0, 1, 0, 2) * 100, (0, 1, 2)),
                (tuple(range(500)), tuple(range(9))),
                (tuple(range(500)), tuple(range(97))),
                (tuple(range(500)), tuple(range(129))),
                (tuple(range(500)), tuple(range(500))),
            ):
                fail_at(items, prefix, error_type("expected"), at_finish)


if __name__ == "__main__":
    examples()
    hostile()
    errors()
