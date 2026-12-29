"""Independent checks of ordered calls, shared answers and type safety."""

import candidate


def exact(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want)
        assert got is want or got == want


def hand():
    def count(record):
        return int(record.partition(b"/")[0])

    def cartons(units):
        return (units + 5) // 6

    rows = (b"13/A", b"06/B", b"13/C", b"00/D", b"13/A")
    exact(candidate.run(count, cartons, ()), ())
    exact(candidate.run(count, cartons, rows[:1]), (3,))
    exact(candidate.run(count, cartons, rows), (3, 1, 3, 0, 3))
    exact(candidate.run(count, cartons, rows * 150), (3, 1, 3, 0, 3) * 150)


def sharing():
    calls = []

    def prepare(x):
        calls.append(("p", x))
        return str(x % 13)

    def finish(s):
        calls.append(("f", s))
        return int(s) - 7

    items = tuple(range(3000))
    expected = tuple(x % 13 - 7 for x in items)
    exact(candidate.run(prepare, finish, items), expected)
    trace = []
    for x in items:
        trace.append(("p", x))
        if x < 13:
            trace.append(("f", str(x)))
    assert calls == trace
    calls.clear()
    exact(candidate.run(prepare, finish, items), expected)
    assert calls == trace

    # Different raw keys can collide without sharing their answers.
    assert hash(-1) == hash(-2)
    pattern = (-1, -2, 0, 1, 2, 1 << 220, -(1 << 251))
    block = tuple(pattern[i % len(pattern)] for i in range(256))
    data = block + block[::-1] + block
    visits = []

    def identity(x):
        visits.append(x)
        return x

    def transform(x):
        return {0: None, 1: False, 2: 0}.get(x, 11 * x)

    exact(candidate.run(identity, transform, data), tuple(map(transform, data)))
    assert visits == list(pattern)

    # Cross the table limit, begin a period late, and return to unique values.
    distinct = tuple(range(9408))
    exact(candidate.run(lambda x: x, transform, distinct), tuple(map(transform, distinct)))
    for period in (1, 17, 317, 769):
        seen = []

        def stage(x):
            return x if x < 1800 or x >= 7500 else 10000 + x % period

        def observe(v):
            seen.append(v)
            return 3 * v

        exact(candidate.run(stage, observe, distinct), tuple(3 * stage(x) for x in distinct))
        assert len(seen) < len(distinct)


def forbidden(*args):
    raise AssertionError("unsupported key operation")


class DifficultType(type):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Opaque(metaclass=DifficultType):
    __eq__ = __ne__ = __lt__ = __hash__ = __str__ = __repr__ = __bool__ = forbidden


class Number(int, metaclass=DifficultType):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Word(str):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Blob(bytes):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Unhashable:
    __hash__ = None
    __eq__ = __bool__ = forbidden


def types():
    other = (False, True, 0.0, None, Opaque(), Number(1), Word("q"), Blob(b"q"),
             Unhashable(), (Opaque(),))
    events = []

    def first(x):
        events.append("p")
        return x

    def last(x):
        events.append("f")
        return type(x)

    inputs = other * 72
    got = candidate.run(first, last, inputs)
    assert events == ["p", "f"] * len(inputs)
    assert all(t is type(x) for t, x in zip(got, inputs))

    mixed = (0, 1, b"q", "q", b"", "") + other
    for rows in (mixed * 80, (0,) + other + (0,) * 245,
                 (b"q",) * 256 + ("q",) * 256 + (1,) * 256 + (True,) * 256):
        got = candidate.run(lambda x: x, type, rows)
        assert type(got) is tuple and len(got) == len(rows)
        assert all(t is type(x) for t, x in zip(got, rows))
        got = candidate.run(rows.__getitem__, type, tuple(range(len(rows))))
        assert all(t is type(x) for t, x in zip(got, rows))

    # A cached result can itself forbid all operations.
    sentinel = Opaque()
    inputs = tuple(range(400))
    got = candidate.run(lambda x: x % 2, lambda v: sentinel, inputs)
    assert len(got) == len(inputs) and all(value is sentinel for value in got)

    # Text and bytes with identical contents must live in different tables.
    keys = (0, "", b"", -1, -2, "q", b"q")
    visits = []

    def identify(value):
        visits.append(value)
        return type(value)

    got = candidate.run(lambda i: keys[i % len(keys)], identify, inputs)
    exact(got, tuple(type(keys[i % len(keys)]) for i in inputs))
    exact(tuple(visits), keys)

    def different(i):
        if i % 3 == 0:
            return i
        if i % 3 == 1:
            return str(i)
        return i.to_bytes(2, "big")

    # More distinct values across the three tables than their shared limit.
    distinct = tuple(range(9217))
    got = candidate.run(different, lambda x: x, distinct)
    exact(got, tuple(map(different, distinct)))


def fail_at(items, position, second, error):
    calls = []
    pivot = items[position]

    def prepare(x):
        calls.append(("p", x))
        if x == pivot and not second:
            raise error("source")
        return x

    def finish(x):
        calls.append(("f", x))
        if x == pivot and second:
            raise error("target")
        return x

    try:
        candidate.run(prepare, finish, items)
    except Exception as exc:
        assert type(exc) is (RuntimeError if error is StopIteration else error)
        if error is not StopIteration:
            assert exc.args == ("target" if second else "source",)
    else:
        raise AssertionError("callback error lost")

    expected = []
    for x in items[:position]:
        expected.extend((("p", x), ("f", x)))
    expected.append(("p", pivot))
    if second:
        expected.append(("f", pivot))
    assert calls == expected


def main():
    hand()
    sharing()
    types()
    for error in (StopIteration, KeyError, ValueError):
        for second in (True, False):
            for rows, pos in (((1,), 0), ((3, 4, 5), 1), ((7, 8, 9) * 90, 2),
                              (tuple(range(256)), 255), (tuple(range(600)), 312),
                              (tuple(range(600)), 599)):
                fail_at(rows, pos, second, error)


if __name__ == "__main__":
    main()
