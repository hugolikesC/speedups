"""Contract checks for the two-stage map."""

import candidate


def same(x):
    return x


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    actual = candidate.run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for answer, reference in zip(actual, expected):
        assert type(answer) is type(reference) and answer == reference


def examples():
    # Distinct shelf entries can share the same display category.
    rows = tuple(f"{i}/{name}" for i, name in enumerate(
        ("paper", "ink", "paper", "clay") * 72))
    result = candidate.run(lambda s: s.partition("/")[2], str.upper, rows)
    assert result == ("PAPER", "INK", "PAPER", "CLAY") * 72
    assert candidate.run(same, same, ()) == ()
    assert candidate.run(str.lower, len, ("WINDOW",)) == (6,)
    source = ("red", "blue") * 150
    assert candidate.run(same, str.upper, source) == ("RED", "BLUE") * 150
    assert candidate.run(same, str.lower, source) == source


def traffic():
    # Two adjacent keys collide on CPython, including in the prepared table.
    assert hash(-1) == hash(-2)
    compare(same, lambda x: None if x == -1 else False, (-2, -1) * 90)
    compare(lambda i: -1 - i % 2, same, tuple(range(420)))
    compare(lambda x: x // 2, lambda y: y << 85, tuple(range(12500)))
    compare(same, lambda x: 7 - x, tuple(i // 2 for i in range(12500)))
    compare(lambda x: str(x % 9), str.upper, tuple(range(5000)))
    compare(lambda x: x[::-1], len, (b"x", b"", b"tree") * 870)
    compare(same, lambda x: x * 2, tuple(i << 201 for i in range(5000)))
    compare(same, same, ("a",) * 1300 + tuple(range(8200)) + (b"b",) * 1400)
    for n in (0, 1, 15, 31, 32, 33, 48, 64, 80, 81, 127, 256, 257, 901):
        compare(lambda i: (i % 13) - 6, lambda x: x * x, tuple(range(n)))

    # A new intermediate starts recurring only in the final 64 positions.
    seen = []

    def finish(x):
        seen.append(x)
        return x + 1

    for n in (256, 610, 900, 9300):
        seen.clear()
        keys = tuple(range(n))
        result = candidate.run(lambda x: x if x < n - 64 else -1, finish, keys)
        assert result == tuple(range(1, n - 63)) + (0,) * 64
        assert 0 < seen.count(-1) < 64

    # The last section changes from repeated sources to repeated intermediates.
    seen.clear()
    keys = (0,) * 192 + tuple(range(1, 65))
    result = candidate.run(lambda x: 7 if x else 8, finish, keys)
    assert result == (9,) * 192 + (8,) * 64
    assert 0 < seen.count(7) < 64


def ordered():
    events = []

    def prepare(x):
        events.append(2 * x)
        return x + 1

    def finish(y):
        events.append(2 * y - 1)
        return -y

    result = candidate.run(prepare, finish, tuple(range(1024)))
    assert result == tuple(range(-1, -1025, -1))
    assert events == list(range(2048))


def forbidden(*args):
    raise AssertionError("unexpected use of an ineligible object")


class UnfriendlyType(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Trap(metaclass=UnfriendlyType):
    __slots__ = ()
    __hash__ = __eq__ = __ne__ = __bool__ = __lt__ = forbidden
    __str__ = __repr__ = __iter__ = __getattribute__ = forbidden


class Unhashable:
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __bool__ = forbidden


class Number(int, metaclass=UnfriendlyType):
    __hash__ = __eq__ = __ne__ = __int__ = __bool__ = forbidden


class Text(str):
    __hash__ = __eq__ = __ne__ = __str__ = __bool__ = forbidden


class Binary(bytes):
    __hash__ = __eq__ = __ne__ = __bytes__ = __bool__ = forbidden


def describe(x):
    t = type(x)
    if t is int or t is str or t is bytes or t is bool or t is float:
        return x
    if t is Number:
        return "number subclass"
    if t is Text:
        return "text subclass"
    if t is Binary:
        return "bytes subclass"
    return None


def mixed():
    unsafe = (Trap(), Unhashable(), Number(1), Text("a"), Binary(b"a"),
              True, False, 1.0, 0.0, (1,), None)
    events = []

    def prepare(x):
        events.append(1)
        return x

    def finish(x):
        events.append(2)
        return None

    rows = unsafe * 110
    assert candidate.run(prepare, finish, rows) == (None,) * len(rows)
    assert events == [1, 2] * len(rows)
    pool = (1, "a", b"a", 0, "", b"", 1, "a", b"a", 0) + unsafe
    compare(same, describe, pool * 127)
    compare(lambda i: pool[i % len(pool)], describe, tuple(range(1200)))
    compare(same, describe, ("a",) * 16 + unsafe * 48)
    compare(same, describe, (1,) * 16 + unsafe * 48)
    compare(same, describe, (b"a",) * 16 + unsafe * 48)
    opaque = Trap()
    outputs = candidate.run(lambda x: x % 3, lambda y: opaque, tuple(range(600)))
    assert len(outputs) == 600 and all(type(x) is Trap for x in outputs)


def failures():
    # Short direct, observation, quiet gap, source hits, prepared hits and both.
    jobs = (
        ((0, 1, 2), 2, same),
        (tuple(range(120)), 5, same),
        (tuple(range(120)), 44, same),
        ((0, 1) * 8 + tuple(range(16, 130)), 42, same),
        (tuple(range(130)), 42, lambda x: x % 4 if x < 16 else x),
        ((0, 1, 2, 3) * 4 + tuple(range(16, 130)), 42,
         lambda x: x % 2 if x < 16 else x),
    )
    for items, target, project in jobs:
        for where in ("prepare", "finish"):
            for error in (StopIteration, KeyError, ArithmeticError, ValueError):
                events = []

                def prepare(x):
                    events.append(("prepare", x))
                    if x == target and where == "prepare":
                        raise error("bad record")
                    return project(x)

                def finish(x):
                    events.append(("finish", x))
                    if x == target and where == "finish":
                        raise error("bad record")
                    return x

                try:
                    candidate.run(prepare, finish, items)
                except Exception as exc:
                    assert type(exc) is (RuntimeError if error is StopIteration else error)
                    assert events[-1] == (where, target)
                    assert events.count(("prepare", target)) == 1
                    assert all(x <= target for _, x in events)
                    if where == "finish":
                        assert events[-2] == ("prepare", target)
                else:
                    raise AssertionError("callback error was lost")


if __name__ == "__main__":
    examples()
    traffic()
    ordered()
    mixed()
    failures()
