"""Check ordered composition, including values that cannot be dictionary keys."""

from sys import hash_info

import candidate


def identity(x):
    return x


def forbidden(*args):
    raise AssertionError("unexpected object operation")


class Strict(type):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Opaque(metaclass=Strict):
    __eq__ = __ne__ = __lt__ = __hash__ = __repr__ = __bool__ = forbidden
    __getattribute__ = __int__ = __bytes__ = __str__ = forbidden


class Unhashable(Opaque):
    __hash__ = None


class Number(int, metaclass=Strict):
    __eq__ = __hash__ = __int__ = __bool__ = forbidden


class Text(str, metaclass=Strict):
    __eq__ = __hash__ = __str__ = __bool__ = forbidden


class Blob(bytes, metaclass=Strict):
    __eq__ = __hash__ = __bytes__ = __bool__ = forbidden


def verify(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    actual = candidate.run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for got, wanted in zip(actual, expected):
        t = type(wanted)
        assert type(got) is t
        if t is int or t is bytes or t is str:
            assert got == wanted
        else:
            # These opaque outputs were passed through unchanged.
            assert got is wanted


def mixed():
    unsafe = (None, False, True, 1.0, Number(1), Text("A"), Blob(b"A"),
              Opaque(), Unhashable(), (Opaque(),))
    sequence = []

    def p(x):
        sequence.append(0)
        return x

    def f(y):
        sequence.append(1)
        return y

    items = unsafe * 100
    out = candidate.run(p, f, items)
    assert sequence == [0, 1] * len(items)
    assert len(out) == len(items) and all(x is y for x, y in zip(out, items))
    pool = (1, "A", b"A", 0) * 8 + unsafe
    verify(identity, identity, pool * 200)
    verify(lambda x: pool[x % len(pool)], identity, tuple(range(9000)))
    verify(identity, lambda x: unsafe[x % len(unsafe)], tuple(range(4)) * 200)


def traffic():
    events = []

    def p(x):
        events.append(("p", x))
        return x // 2

    def f(y):
        events.append(("f", y))
        return y * 3

    distinct = tuple(range(12_000))
    out = candidate.run(p, f, distinct)
    assert out == tuple((x // 2) * 3 for x in distinct)
    assert tuple(x for tag, x in events if tag == "p") == distinct
    assert len(events) < 2 * len(distinct)
    for i, (tag, x) in enumerate(events):
        if tag == "f":
            prev, value = events[i - 1]
            assert prev == "p" and value // 2 == x

    events.clear()
    candidate.run(f, p, distinct)
    assert events == [e for x in distinct for e in (("f", x), ("p", 3 * x))]

    repeated = tuple(x for x in range(5100) for _ in range(3))
    for _ in range(2):
        events.clear()
        assert candidate.run(p, f, repeated) == tuple((x // 2) * 3 for x in repeated)
        assert events[:2] == [("p", 0), ("f", 0)]
        assert sum(tag == "p" for tag, _ in events) < len(repeated)

    keys = tuple(v for x in range(1800) for v in (x, str(x), str(x).encode("ascii")))
    verify(identity, identity, tuple(x for x in keys for _ in range(2)) + keys[:40])
    collisions = (-1, -2) + tuple(i * hash_info.modulus for i in range(-12, 13))
    verify(identity, str, collisions * 200)
    verify(lambda x: collisions[x % len(collisions)], str, distinct)
    verify(lambda x: x % 7, str, distinct + repeated + distinct[::-1])


def failing(before, collapse, stage, error, after):
    events = []

    def p(x):
        if x < 0:
            events.append(("p", x))
            if stage == "p" and x == -1:
                raise error
            return x
        return 0 if collapse else x

    def f(x):
        if x < 0:
            events.append(("f", x))
            if stage == "f" and x == -1:
                raise error
        return x

    try:
        candidate.run(p, f, before + (-1,) + after)
    except (RuntimeError, ValueError, KeyError) as caught:
        if isinstance(error, StopIteration):
            assert type(caught) is RuntimeError
        else:
            assert caught is error
    else:
        raise AssertionError("lost callback exception")
    expected = [("p", -1)] if stage == "p" else [("p", -1), ("f", -1)]
    assert events == expected


def main():
    assert candidate.run(forbidden, forbidden, ()) == ()
    assert candidate.run(identity, str, (-7,)) == ("-7",)
    # Shelf numbers in the same hundred share an aisle label.
    assert candidate.run(lambda x: x // 100, lambda y: "A" + str(y),
                         (217, 205, 914, 210)) == ("A2", "A2", "A9", "A2")
    mixed()
    traffic()
    for length in (0, 7, 8, 31, 127, 128, 136, 399, 8193):
        seq = tuple(range(length))
        for before, collapse in ((seq, False), (seq, True), ((0,) * length, False)):
            for stage in ("p", "f"):
                for kind in (StopIteration, KeyError, ValueError, RuntimeError):
                    failing(before, collapse, stage, kind("callback"), (-2,) * 40)
                failing(before, collapse, stage, StopIteration(), ())
    print("Dual map checks passed")


if __name__ == "__main__":
    main()
