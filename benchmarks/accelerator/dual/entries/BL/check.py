"""Functional checks for ordered composition and exact primitive reuse."""

from itertools import product
from sys import hash_info

import candidate


def forbidden(*args):
    raise AssertionError("unexpected operation on an opaque value")


class StrictType(type):
    __eq__ = __ne__ = __hash__ = __repr__ = __bool__ = forbidden


class Opaque(metaclass=StrictType):
    __slots__ = ()
    __getattribute__ = __repr__ = __str__ = __bool__ = forbidden
    __eq__ = __ne__ = __hash__ = __iter__ = __len__ = forbidden


class Unhashable:
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = forbidden


class SpecialInt(int, metaclass=StrictType):
    __slots__ = ()
    __eq__ = __ne__ = __hash__ = __mod__ = __index__ = __int__ = forbidden


class SpecialText(str, metaclass=StrictType):
    __slots__ = ()
    __eq__ = __ne__ = __hash__ = __str__ = forbidden


class SpecialBytes(bytes, metaclass=StrictType):
    __slots__ = ()
    __eq__ = __ne__ = __hash__ = __bytes__ = forbidden


def same(value):
    return value


def check(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    actual = candidate.run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b


def hand():
    # Fifty numbered cards per tray, starting with card 1 in tray 1.
    visits = []

    def tray(card):
        visits.append(card)
        return 1 + (card - 1) // 50

    def label(number):
        visits.append(-number)
        return f"Tray {number:02d}"

    cards = (50, 51, 100, 1, 101, 52)
    expected = ("Tray 01", "Tray 02", "Tray 02", "Tray 01", "Tray 03", "Tray 02")
    assert candidate.run(tray, label, cards) == expected
    assert visits == [50, -1, 51, -2, 100, 1, 101, -3, 52]
    assert candidate.run(forbidden, forbidden, ()) == ()
    check(tray, label, (51,))
    check(same, same, (None,))


def locality():
    def tagged(x):
        return (None, False, 0, b"", "", x)[x % 6]

    distinct = tuple(range(9000))
    repeated = (17, 17, 5, -2, 9, 17, 0) * 800
    check(same, tagged, distinct)
    check(same, tagged, repeated)
    check(same, tagged, distinct + repeated + distinct)
    check(same, tagged, repeated + distinct + repeated)

    calls = []

    def finish(value):
        calls.append(value)
        return tagged(value)

    actual = candidate.run(lambda i: i % 19, finish, distinct)
    assert calls == list(range(19))
    assert actual == tuple(tagged(i % 19) for i in distinct)
    check(lambda i: i % 19, tagged, distinct)
    check(lambda i: i % 19, lambda x: x + 100, distinct)

    # Three unequal keys with one Python hash and one front slot. The
    # second modulus separates them, so later requests can all be hits.
    step = 255 * hash_info.modulus
    keys = tuple((i % 3 - 1) * step for i in range(255))
    assert len(set(map(hash, keys))) == 1
    calls.clear()
    assert candidate.run(same, finish, keys) == tuple(map(tagged, keys))
    assert calls == [-step, 0, step]
    # Force the alternate slots to collide as well.
    check(same, same, tuple(x * 257 for x in keys))
    check(same, same, (-2, -1, 2**210, -(2**210)) * 80)


def mixed():
    values = (0, b"", "", False, 0.0, None, 1, True, 1.0, (), frozenset())
    check(same, same, values * 31)
    for four in product(values[:6], repeat=4):
        check(same, same, four)
    check(same, same, tuple(bytes(bytearray(b"card")) if i % 2 else "card"
                            for i in range(301)))

    opaque = (Opaque(), Unhashable(), SpecialInt(7), SpecialText("tray"),
              SpecialBytes(b"tray"), True, 0.5, None)
    events = []

    def prepare(x):
        events.append("p")
        return x

    def finish(x):
        events.append("f")
        return Opaque()

    items = opaque * 45
    outputs = candidate.run(prepare, finish, items)
    assert events == ["p", "f"] * len(items)
    assert len(outputs) == len(items) and all(type(x) is Opaque for x in outputs)
    outputs = candidate.run(lambda x: b"fixed", finish, items)
    assert len(outputs) == len(items) and all(type(x) is Opaque for x in outputs)
    # No eligible keys until after the direct region. Only then can the
    # two tables be allocated, including a collision between 0 and b"".
    late = opaque * 16 + (0, b"", "", 1, 0, b"") * 48
    check(same, lambda x: type(x) is int, late)

    # Preserve the type boundary even beside a matching exact primitive.
    items = (7, opaque[2], "tray", opaque[3], b"tray", opaque[4]) * 60
    types = (int, SpecialInt, str, SpecialText, bytes, SpecialBytes) * 60
    actual = candidate.run(same, same, items)
    assert len(actual) == len(types)
    assert all(type(x) is want for x, want in zip(actual, types))


def errors():
    # Unique keys ensure that both callbacks must run at every position.
    for length, bad, stride in ((1, 0, 1), (40, 12, 1), (5, 3, 5), (170, 64, 1),
                                (170, 83, 1), (170, 127, 1), (170, 140, 1)):
        items = tuple(i * stride for i in range(length))
        for stage in ("p", "f"):
            for error in (StopIteration, KeyError, ValueError):
                events = []

                def apply(which, x):
                    events.append((which, x))
                    if x == items[bad] and stage == which:
                        raise error("label error")
                    return x

                try:
                    candidate.run(lambda x: apply("p", x), lambda x: apply("f", x), items)
                except Exception as exc:
                    assert type(exc) is (RuntimeError if error is StopIteration else error)
                    if error is not StopIteration:
                        assert exc.args == ("label error",)
                else:
                    raise AssertionError("missing callback error")
                expected = [(s, x) for x in items[:bad] for s in ("p", "f")]
                expected.append(("p", items[bad]))
                if stage == "f":
                    expected.append(("f", items[bad]))
                assert events == expected


if __name__ == "__main__":
    hand()
    locality()
    mixed()
    errors()
