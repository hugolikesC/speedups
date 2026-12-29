"""Deterministic correctness and callback-order checks for candidate.run."""

from itertools import product
from sys import hash_info

from candidate import run


def forbidden(*args, **kwargs):
    raise AssertionError("touched an opaque value or compared its type")


class Guard(type):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Opaque(metaclass=Guard):
    __slots__ = ()
    __getattribute__ = __hash__ = __eq__ = __ne__ = __lt__ = forbidden
    __repr__ = __str__ = __bytes__ = __int__ = __bool__ = forbidden


class Unhashable(Opaque):
    __slots__ = ()
    __hash__ = None


class SpecialInt(Opaque, int):
    __slots__ = ()


class SpecialStr(Opaque, str):
    __slots__ = ()


class SpecialBytes(Opaque, bytes):
    __slots__ = ()


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    elif type(expected) is not Unhashable:
        assert actual == expected


def identity(x):
    return x


def checked(items, prepare=identity, finish=identity):
    """Compare to independent direct evaluation and observe the calls saved."""
    counts = [0, 0]

    def first(x):
        counts[0] += 1
        return prepare(x)

    def second(y):
        counts[1] += 1
        return finish(y)

    expected = tuple(finish(prepare(x)) for x in items)
    exact(run(first, second, items), expected)
    return tuple(counts)


def dispatch():
    tickets = ("north/14", "north/17", "east/25", "north/22", "east/25", "east/48")
    zones = {"north": (4, b"N"), "east": (2, b"E")}
    calls = []

    def prepare(ticket):
        calls.append(ticket)
        return ticket.partition("/")[0]

    def finish(zone):
        calls.append(zone)
        return zones[zone]

    n, e = (4, b"N"), (2, b"E")
    exact(run(prepare, finish, tickets), (n, n, e, n, e, e))
    assert calls == ["north/14", "north", "north/17", "east/25", "east",
                     "north/22", "east/48"]


def families():
    exact(run(forbidden, forbidden, ()), ())
    assert checked((7,), str, lambda s: (s, False)) == (1, 1)
    distinct = tuple(range(10000))
    assert checked(distinct, lambda i: -i, str) == (10000, 10000)
    assert checked(tuple(range(500)) * 20) == (500, 500)
    assert checked(distinct, lambda i: b"", lambda k: None) == (10000, 1)
    assert checked(distinct, lambda i: i % 2, lambda k: (k, Unhashable())) == (10000, 2)
    # At A B C A the two retained entries are A and C. Learn B once more.
    assert checked(distinct, lambda i: (i // 9) % 3) == (10000, 4)

    # Distinct prefix followed by a recurring group. After at most one
    # full checkpoint interval, two cycles suffice to find and index it.
    cycle = tuple(str(i) for i in range(137))
    mids = distinct + cycle * 40
    _, calls = checked(tuple(range(len(mids))), mids.__getitem__)
    assert calls <= len(distinct) + 4096 + 2 * len(cycle)

    # All positive multiples collide, as do -1 and -2 on CPython.
    keys = (-1, -2) + tuple(hash_info.modulus * i for i in range(1, 131))
    assert hash(-1) == hash(-2) and len(set(map(hash, keys[2:]))) == 1
    assert checked(keys * 3) == (132, 132)
    mids = keys[:2] + keys * 3
    assert checked(tuple(range(len(mids))), mids.__getitem__) == (len(mids), 132)


def mixed():
    blocked = (True, 1.0, 1j, None, False, SpecialInt(1), SpecialStr("a"),
               SpecialBytes(b"a"), Opaque(), Unhashable(), (Unhashable(),))
    types = tuple(map(type, blocked))

    def classify(x):
        for i, t in enumerate(types):
            if type(x) is t:
                return (i, False)
        return x

    eligible = (b"a", "a", 1, 0, "", b"")
    seq = (eligible + blocked) * 5
    needed = len(eligible) + 5 * len(blocked)
    assert checked(seq, identity, classify) == (needed, needed)
    mids = (b"a", "a", b"a") + seq
    assert checked(tuple(range(len(mids))), mids.__getitem__, classify) == (len(mids), needed)

    assert checked(blocked * 3, lambda x: b"zone", lambda k: False) == (3 * len(blocked), 1)
    assert checked(("raw",) * 10, lambda x: Opaque(), classify) == (1, 1)
    results = (False, 0, 0.0, "", b"", (), None, Unhashable())
    indices = tuple(range(len(results))) * 2
    assert checked(indices, identity, results.__getitem__) == (8, 8)
    stream = (0, 1) + indices
    assert checked(tuple(range(len(stream))), stream.__getitem__, results.__getitem__) == (18, 8)

    # Exercise changes of exact type in both discovery and indexed mode.
    for keys in product((b"a", "a", -1, -2, True, Unhashable()), repeat=5):
        checked(keys, identity, classify)
        checked((0, 1, 2, 3, 4), keys.__getitem__, classify)


def full_tables():
    # Share the capacity across three types. An old hit delays replacement.
    mixed_keys = tuple((i, str(i), str(i).encode())[i % 3] for i in range(4096))
    # Also introduce a new type for the first time when all slots are taken.
    for keys in (mixed_keys, tuple(range(4096))):
        tail = ("new",) * 32 + keys[0:1] + ("new",) * 80 + (b"new", "new") * 5
        raw = keys + keys + tail
        assert checked(raw)[0] == 4096 + 32 + 64 + 1
        mids = keys[:2] + keys + keys + tail
        counts = checked(tuple(range(len(mids))), mids.__getitem__)
        assert counts[1] == 4096 + 32 + 64 + 1


def exceptions():
    for error in (KeyError, ValueError, RuntimeError, StopIteration):
        for stage in ("prepare", "finish"):
            for prefix, suffix in (((), ()), ((), (4,)), ((0, 1, 2, 2), (4,))):
                calls = []

                def prepare(i):
                    calls.append(("prepare", i))
                    if stage == "prepare" and i == 3:
                        raise error("problem")
                    return ("a", "b", "a", "bad", "later")[i]

                def finish(k):
                    calls.append(("finish", k))
                    if stage == "finish" and k == "bad":
                        raise error("problem")
                    return k

                try:
                    run(prepare, finish, prefix + (3,) + suffix)
                except Exception as caught:
                    if error is StopIteration:
                        assert type(caught) is RuntimeError
                        caught = caught.__cause__
                    assert type(caught) is error and caught.args == ("problem",)
                else:
                    raise AssertionError("lost callback exception")

                expected = [("prepare", 0), ("finish", "a"), ("prepare", 1),
                            ("finish", "b"), ("prepare", 2)] if prefix else []
                expected.append(("prepare", 3))
                if stage == "finish":
                    expected.append(("finish", "bad"))
                assert calls == expected


if __name__ == "__main__":
    dispatch()
    families()
    mixed()
    full_tables()
    exceptions()
    print("All checks passed")
