"""Deterministic checks for typed, ordered two-stage reuse."""

from itertools import product
from sys import hash_info

from candidate import run


def same(a, b):
    assert type(a) is type(b)
    if type(b) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            same(x, y)
    else:
        assert a == b


def checked(items, prepare, finish, expected_calls=None):
    calls = [0, 0]

    def first(x):
        calls[0] += 1
        return prepare(x)

    def second(x):
        calls[1] += 1
        return finish(x)

    actual = run(first, second, items)
    same(actual, tuple(finish(prepare(x)) for x in items))
    if expected_calls is not None:
        assert tuple(calls) == expected_calls
    return actual


def echo(x):
    return x


def forbidden(*args):
    raise AssertionError("unexpected operation on an opaque value")


class Meta(type):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Number(int, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __bool__ = __int__ = forbidden


class Text(str, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __bool__ = __str__ = forbidden


class Data(bytes, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __bool__ = __bytes__ = forbidden


class Opaque(metaclass=Meta):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __bool__ = __repr__ = __str__ = forbidden


def opaque_checks():
    token = Opaque()
    keys = (True, False, 0.0, None, (token,), Number(2), Text("x"), Data(b"x"), token)
    raw = tuple(x for x in keys for _ in range(3))
    n = len(raw)
    checked(raw, echo, lambda x: type(x).__name__, (n, n))
    checked(raw, lambda x: b"shared", len, (n, 1))
    checked(tuple(range(n)), raw.__getitem__, lambda x: type(x).__name__, (n, n))
    reply = run(echo, lambda x: token, (1, 2, 1, 2, 3, 3))
    assert type(reply) is tuple and len(reply) == 6
    assert all(x is token for x in reply)


def isolation():
    events = []

    class Callback:
        __slots__ = ()
        __hash__ = None
        __getattribute__ = __bool__ = __eq__ = forbidden

        def __call__(self, x):
            events.append(x)
            return x

    callback = Callback()
    for _ in range(2):
        events.clear()
        same(run(callback, callback, (1, 2, 1, 2)), (1, 2, 1, 2))
        assert events == [1, 1, 2, 2, 1, 2]


def errors():
    for stage in ("prepare", "finish"):
        for error in (KeyError(3), ValueError("bad input"), StopIteration("stop")):
            events = []

            def first(x):
                events.append(("p", x))
                if stage == "prepare" and x == 6:
                    raise error
                return x // 2

            def second(x):
                events.append(("f", x))
                if stage == "finish" and x == 3:
                    raise error
                return x

            for prefix in ((0, 1, 2, 0, 2), ()):
                expected = []
                if prefix:
                    expected.extend([("p", 0), ("f", 0), ("p", 1), ("p", 2),
                                     ("f", 1), ("p", 0), ("p", 2)])
                expected.append(("p", 6))
                if stage == "finish":
                    expected.append(("f", 3))
                events.clear()
                items = prefix + (6, 8) if prefix else (6,)
                try:
                    run(first, second, items)
                except Exception as raised:
                    if type(error) is StopIteration:
                        assert type(raised) is RuntimeError and raised.__cause__ is error
                    else:
                        assert raised is error
                else:
                    raise AssertionError("callback failure was swallowed")
                assert events == expected


def large_inputs():
    raw = tuple(range(12_303))
    n = len(raw)
    checked(raw, echo, str, (n, n))
    checked((b"label",) * n, len, str, (1, 1))
    checked(raw, lambda x: x // 100, str, (n, 124))
    checked(raw, lambda x: str(x % 113), int, (n, 113))
    checked(raw, lambda x: str(x % 113).encode("ascii"), int, (n, 113))

    # One outlier preserves a full working set. Two adjacent misses reset it.
    pool = tuple((x, str(x), str(x).encode("ascii"))[x % 3] for x in range(4096))
    keys = pool * 2 + ("new",) + pool[:3] * 2
    checked(tuple(range(len(keys))), keys.__getitem__, echo, (len(keys), 4097))
    keys = pool + ("new", b"more") + pool[:3] * 2
    checked(tuple(range(len(keys))), keys.__getitem__, echo, (len(keys), 4101))
    keys = tuple(range(4097)) * 3
    checked(keys, echo, str, (len(keys), 4099))

    # Cross from a distinct stream into cycles, then back into a distinct stream.
    keys = raw + (2, 5, 7, 5) * 2500 + raw[::-1]
    saved = checked(keys, echo, str)
    checked(keys, echo, lambda x: x + 1)
    same(saved, tuple(map(str, keys)))


def main():
    same(run(forbidden, forbidden, ()), ())
    same(run(echo, lambda x: None, (17,)), (None,))
    seats = (1, 2, 9, 5, 3, 10, 5, 5)
    rows = checked(seats, lambda x: (x - 1) // 4, lambda r: f"Row {r + 1}", (7, 3))
    same(rows, ("Row 1", "Row 1", "Row 3", "Row 2", "Row 1", "Row 3", "Row 2", "Row 2"))

    # The integer pairs collide, as do empty text and empty bytes on CPython.
    assert hash(-1) == hash(-2) and hash(1) == hash(hash_info.modulus + 1)
    mixed = (-1, -2, 1, hash_info.modulus + 1, True, 1.0, "", b"", 0, False, None)
    checked(mixed * 12, echo, echo)
    answers = (None, False, 0, "", b"", ())
    checked(tuple(range(99)), lambda x: x % 6, answers.__getitem__)
    for seq in product((0, False, "", b"", 1), repeat=5):
        checked(seq, echo, echo)
        checked((0, 1, 2, 3, 4), seq.__getitem__, echo)
    opaque_checks()
    isolation()
    errors()
    large_inputs()
    print("Passed ordering, type, collision, capacity and callback checks.")


if __name__ == "__main__":
    main()
