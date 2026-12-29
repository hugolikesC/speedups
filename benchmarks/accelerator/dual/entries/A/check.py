"""Deterministic checks for ordered reuse after preparation."""

from itertools import product
from sys import hash_info

import candidate


def identity(x):
    return x


def compare(items, prepare, finish):
    expected = tuple(finish(prepare(x)) for x in items)
    actual = candidate.run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))


def forbidden(*args):
    raise AssertionError("unexpected operation on an opaque value")


class Guard(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=Guard):
    __slots__ = ()
    __eq__ = __ne__ = __lt__ = __bool__ = __hash__ = forbidden
    __int__ = __str__ = __bytes__ = __repr__ = __getattribute__ = forbidden


class Number(Opaque, int):
    __slots__ = ()


class Text(Opaque, str):
    __slots__ = ()


class Data(Opaque, bytes):
    __slots__ = ()


class Unhashable(Opaque):
    __slots__ = ()
    __hash__ = None


def check_mixed():
    for word in product((1, True, 1.0, "a", b"a"), repeat=5):
        compare(word, identity, identity)

    objects = (Opaque(), Number(1), Text("a"), Data(b"a"), Unhashable(),
               (Opaque(),), Opaque, None, True, 1.0)
    items = objects + (1, b"a", 1, "a") + objects + (b"a", "a", 1) + objects
    visits = []
    uncached = []

    def prepare(x):
        visits.append(x)
        return x

    def finish(x):
        t = type(x)
        if t is not int and t is not str and t is not bytes:
            uncached.append(x)
        return x

    actual = candidate.run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(visits) == len(items)
    assert all(x is y for x, y in zip(visits, items))
    assert len(uncached) == 3 * len(objects)
    assert all(x is y for x, y in zip(uncached, objects * 3))
    for x, y in zip(actual, items):
        assert type(x) is type(y)
        assert x is y or x == y

    # Cached answers themselves can forbid hashing, comparison and truth tests.
    token = Unhashable()
    results = candidate.run(identity, lambda x: token, (1, 2, 1, 2, 3, 1))
    assert len(results) == 6 and all(x is token for x in results)


def check_errors():
    for inputs, prefix in (
        ((7,), []),
        ((3, 3, 7, 8), ["p3", "f3", "p3"]),
        ((3, 4, 3, 4, 7, 8), ["p3", "f3", "p4", "f4", "p3", "p4"]),
    ):
        for step in ("p", "f"):
            for error in (StopIteration("stop"), KeyError("missing"), ValueError("bad")):
                events = []

                def prepare(x):
                    events.append(f"p{x}")
                    if x == 7 and step == "p":
                        raise error
                    return x

                def finish(x):
                    events.append(f"f{x}")
                    if x == 7 and step == "f":
                        raise error
                    return x

                try:
                    candidate.run(prepare, finish, inputs)
                except Exception as caught:
                    if type(error) is StopIteration:
                        assert type(caught) is RuntimeError and caught.__cause__ is error
                    else:
                        assert caught is error
                else:
                    raise AssertionError("missing callback error")
                assert events == prefix + (["p7"] if step == "p" else ["p7", "f7"])


def check():
    empty = candidate.run(forbidden, forbidden, ())
    assert type(empty) is tuple and not empty
    compare((99,), lambda x: x // 10, str)
    compare((None, 1, 2, 1), identity, identity)
    # Ten consecutive bin numbers share one row label.
    bins = (11, 19, 23, 12, 22, 25)
    calls = []

    def label(row):
        calls.append(row)
        return f"Row {row}"

    labels = candidate.run(lambda x: x // 10, label, bins)
    assert labels == ("Row 1", "Row 1", "Row 2", "Row 1", "Row 2", "Row 2")
    assert calls == [1, 2]

    distinct = tuple(range(12000))
    compare(distinct, lambda x: x + 7, lambda x: 3 * x)
    compare((3,) * 12000, identity, str)
    calls.clear()
    output = candidate.run(lambda x: x % 43, label, distinct)
    assert output == tuple(f"Row {x % 43}" for x in distinct)
    assert len(calls) < len(distinct)

    p = hash_info.modulus
    compare((0, p, 0, p * 2, -1, -2, -p, p) * 1500, identity, str)
    falsey = (None, False, 0, "", b"", ())
    compare(distinct, lambda x: x % 6, falsey.__getitem__)

    # A full index still permits hits. An unseen key restarts detection.
    cycle = (0, 1, 0) + tuple(range(2, 4096)) + tuple(range(4096)) + (4096,)
    calls.clear()
    labels = candidate.run(identity, label, cycle * 2)
    assert labels == tuple(f"Row {x}" for x in cycle * 2)
    assert calls == list(range(4097)) * 2
    compare(cycle, identity, lambda x: -x)

    # All three types share the same total key budget.
    pool = tuple((x, str(x), str(x).encode("ascii"))[x % 3] for x in range(4097))
    calls.clear()

    def echo(x):
        calls.append(x)
        return x

    mixed = tuple(pool[i] for i in cycle * 2)
    assert candidate.run(identity, echo, mixed) == mixed
    assert calls == list(pool) * 2

    # A long distinct prefix need not prevent later reuse.
    changing = distinct + (21, 23) * 6000
    calls.clear()
    assert candidate.run(identity, echo, changing) == changing
    assert len(calls) < len(changing)
    check_mixed()
    check_errors()
    print("All ordered reuse checks passed")


if __name__ == "__main__":
    check()
