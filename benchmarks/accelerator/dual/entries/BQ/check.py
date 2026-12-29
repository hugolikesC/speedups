"""Ordered differential checks for the two lookup levels."""

import sys

from candidate import run


def identity(value):
    return value


def exact(got, expected):
    assert type(got) is type(expected)
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for a, b in zip(got, expected):
            exact(a, b)
    else:
        assert got == expected


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    exact(run(prepare, finish, items), expected)


def ordinary():
    def trays(pieces):
        return (pieces + 11) // 12

    def label(count):
        return f"{count} tray" if count == 1 else f"{count} trays"

    exact(run(trays, label, ()), ())
    exact(run(trays, label, (13,)), ("2 trays",))
    pieces = (1, 12, 13, 24, 25, 13, 1, 14, 37)
    exact(run(trays, label, pieces), ("1 tray", "1 tray", "2 trays", "2 trays",
                                     "3 trays", "2 trays", "1 tray", "2 trays",
                                     "4 trays"))
    compare(trays, label, pieces * 500)

    distinct = tuple(range(9103))
    compare(lambda x: x * x, lambda x: -x, distinct)
    names = tuple("rack-" + str(i % 83) for i in distinct)
    compare(str.upper, str.encode, names)
    compare(bytes.lower, bytes.decode, tuple(map(str.encode, names[::-1])))
    compare(lambda i: str(i % 11), lambda s: s + "!", distinct)

    # All raw inputs differ. Each output type must survive a table hit.
    answers = (None, False, 0, "", b"", True, -1, (False, None))
    calls = []

    def render(band):
        calls.append(band)
        return answers[band]

    for _ in range(2):
        calls.clear()
        got = run(lambda x: x % 8, render, distinct)
        exact(got, tuple(answers[x % 8] for x in distinct))
        assert calls == list(range(8))


def forbidden(*args):
    raise AssertionError("an opaque input was inspected")


class GuardMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Guard(metaclass=GuardMeta):
    __eq__ = __ne__ = __hash__ = __bool__ = __str__ = __repr__ = forbidden
    __getattribute__ = forbidden


class Number(int):
    __eq__ = __ne__ = __hash__ = __int__ = forbidden


class Text(str):
    __eq__ = __ne__ = __hash__ = __str__ = forbidden


class Data(bytes):
    __eq__ = __ne__ = __hash__ = __bytes__ = forbidden


class Unhashable(tuple):
    __hash__ = None
    __eq__ = __ne__ = forbidden


def mixed():
    opaque = (Guard(), Number(1), Text("x"), Data(b"x"), Unhashable((1,)), True, 1.0)
    for value in opaque:
        events = []

        def prepare(x):
            events.append("p")
            return x

        def finish(x):
            events.append("f")
            return x

        result = run(prepare, finish, (value,) * 40)
        assert events == ["p", "f"] * 40
        assert all(type(x) is type(value) for x in result)

    regular = (b"x", "x", 1, True, 1.0, 0, False, b"", "", None)
    for i in range(len(regular)):
        seq = (regular[i:] + regular[:i]) * 30
        compare(identity, identity, seq)
        compare(lambda x: seq[x % len(seq)], identity, tuple(range(300)))

    values = opaque + regular
    got = run(identity, identity, values * 17)
    assert type(got) is tuple and len(got) == len(values) * 17
    assert all(type(x) is type(y) for x, y in zip(got, values * 17))
    assert all(type(x) is Guard for x in run(identity, lambda v: Guard(), (1, 2) * 30))


def ordered_hits():
    events = []

    def bucket(x):
        events.append(("prepare", x))
        return x // 10

    def stamp(group):
        events.append(("finish", group))
        return None if group else False

    inputs = (1, 1, 2, 10, 11, 2, 10, 11)
    exact(run(bucket, stamp, inputs),
          (False, False, False, None, None, False, None, None))
    # 2 and 10 collide in the raw table. Each prepared group stays resident.
    assert events == [("prepare", 1), ("finish", 0), ("prepare", 2),
                      ("prepare", 10), ("finish", 1), ("prepare", 11),
                      ("prepare", 2), ("prepare", 10)]


def collisions():
    p = sys.hash_info.modulus
    keys = (23, 23 + p, 23 + 5 * p, -1, -2, 23 + p, 23)
    assert hash(keys[0]) == hash(keys[1]) == hash(keys[2])
    compare(identity, lambda x: (x, -x), keys * 99)
    compare(lambda i: keys[i % len(keys)], identity, tuple(range(800)))
    compare(lambda x: x & 4095, identity, (1, 4097, 8193, -4095) * 1300)


def errors():
    for items, failing in (((1,), 1), (tuple(range(50)), 0), (tuple(range(50)), 41),
                           ((0, 0, 1, 1, 2, 3, 4, 5, 6), 3)):
        for kind in (KeyError, ValueError, StopIteration):
            for stage in ("prepare", "finish"):
                failure = kind("missing")
                events = []

                def invoke(which, x):
                    events.append((which, x))
                    if which == stage and x == failing:
                        raise failure
                    return x

                try:
                    run(lambda x: invoke("prepare", x), lambda x: invoke("finish", x), items)
                except Exception as exc:
                    if kind is StopIteration:
                        assert type(exc) is RuntimeError and exc.__cause__ is failure
                    else:
                        assert exc is failure
                else:
                    raise AssertionError("callback error was lost")
                expected = []
                for item in dict.fromkeys(items):
                    expected.append(("prepare", item))
                    if item == failing and stage == "prepare":
                        break
                    expected.append(("finish", item))
                    if item == failing:
                        break
                assert events == expected


if __name__ == "__main__":
    ordinary()
    mixed()
    ordered_hits()
    collisions()
    errors()
    print("All ordered lookup checks passed.")
