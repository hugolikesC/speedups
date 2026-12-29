"""Differential checks for ordered reuse before and after preparation."""

from sys import hash_info

from candidate import run


def forbidden(*args):
    raise AssertionError("unexpected operation on a foreign value")


class Guarded(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Opaque(metaclass=Guarded):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __lt__ = __bool__ = __repr__ = __str__ = forbidden


class Number(int, metaclass=Guarded):
    __hash__ = __eq__ = __ne__ = __bool__ = __int__ = forbidden


class Word(str, metaclass=Guarded):
    __hash__ = __eq__ = __ne__ = __bool__ = __str__ = forbidden


class Blob(bytes, metaclass=Guarded):
    __hash__ = __eq__ = __ne__ = __bool__ = __bytes__ = forbidden


def identity(x):
    return x


def exact(got, expected):
    assert type(got) is tuple and len(got) == len(expected)
    for x, y in zip(got, expected):
        assert type(x) is type(y) and x == y


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    exact(run(prepare, finish, items), expected)


def examples():
    exact(run(forbidden, forbidden, ()), ())
    exact(run(identity, identity, (None,)), (None,))
    rows = (b"17/elm", b"18/ash", b"19/elm")
    names = (b"SHELF ELM", b"SHELF ASH", b"SHELF ELM")
    exact(run(lambda x: x.split(b"/")[1], lambda s: b"SHELF " + s.upper(),
              rows * 50), names * 50)

    def display(x):
        return (None, False, 0, True, 1, "one", b"one")[x % 7]

    unique = tuple(range(12001))
    compare(identity, display, unique)
    compare(identity, display, tuple(x // 2 for x in unique))
    compare(lambda x: x // 2, display, unique)
    compare(lambda x: x % 7, display, unique)
    compare(identity, display, (4,) * 12001)
    # A new function and the same keys must have no state from previous runs.
    exact(run(identity, identity, (4,) * 99), (4,) * 99)


def transitions():
    values = tuple(range(9000))
    for left, right in ((0, 3000), (5000, 9000), (2000, 6000)):
        prepared, finished = [], []

        def classify(x):
            prepared.append(x)
            return -1 - x % 5 if left <= x < right else x

        def format_group(x):
            finished.append(x)
            return str(x)

        expect = tuple(str(-1 - x % 5 if left <= x < right else x) for x in values)
        exact(run(classify, format_group, values), expect)
        assert tuple(prepared) == values and len(finished) < len(values)

    # Sweep both cache levels with more than 4096 keys per level.
    pairs = tuple(x for i in range(5000) for x in (i, i, i + 5000, i + 5000))
    compare(lambda x: x % 5000, lambda x: -x, pairs)
    # A stream can change from repeating raw keys to repeating only group keys.
    changing = (42,) * 1300 + values + (42,) * 900
    compare(lambda x: x % 13, lambda y: y * y, changing)

    # Align a novel header with what would be a fixed sampling period.
    def phase(x):
        return x if x < 445 or (x - 445) % 511 < 24 else -1

    seen = []

    def record(x):
        seen.append(x)
        return x

    expected = tuple(map(phase, values))
    exact(run(phase, record, values), expected)
    assert seen.count(-1) < expected.count(-1)


def mixed_types():
    foreign = (Opaque(), Word("a"), Blob(b"a"), Number(1), True, 1.0, None)
    classes = (Opaque, Word, Blob, Number, bool, float, type(None), int, str, bytes)

    def category(x):
        return next(i for i, kind in enumerate(classes) if type(x) is kind)

    calls = []

    def first(x):
        calls.append(0)
        return x

    def second(x):
        calls.append(1)
        return category(x)

    exact(run(first, second, foreign * 200), tuple(range(7)) * 200)
    assert calls == [0, 1] * (200 * len(foreign))
    mix = (1, "a", b"a", 1, 1, 1) + foreign + (b"a", "a")
    compare(identity, category, mix * 500)
    compare(lambda x: mix[x % len(mix)], category, tuple(range(5000)))
    marker = Opaque()
    result = run(identity, lambda x: marker, (2, 4) * 90)
    assert type(result) is tuple and len(result) == 180
    assert all(type(x) is Opaque for x in result)

    m = hash_info.modulus
    collisions = (-1, -2, 0, m, 2 * m, -m, 3 * m, m << 255)
    compare(identity, lambda value: value + 1, collisions * 1000)
    compare(lambda i: collisions[i % 8], identity, tuple(range(5000)))


def failures():
    def exercise(rows, bad, stage, error_type, expected_events, group=identity):
        events = []
        error = error_type("broken record")

        def call(which, x):
            events.append((which, x))
            if which == stage and x == bad:
                raise error
            return group(x) if which == 0 else x

        try:
            run(lambda x: call(0, x), lambda x: call(1, x), rows)
        except Exception as caught:
            if error_type is StopIteration:
                assert type(caught) is RuntimeError
            else:
                assert caught is error
        else:
            raise AssertionError("missing callback error")
        assert events == expected_events

    for error_type in (StopIteration, KeyError, ValueError):
        for stage in (0, 1):
            # Include the short direct path, both sides of a probe boundary,
            # a long distinct interval and the final position.
            for n, bad in ((1, 0), (7, 3), (80, 23), (80, 24), (80, 63),
                           (1300, 700), (1300, 1299)):
                events = [(s, i) for i in range(bad) for s in (0, 1)]
                events.extend((s, bad) for s in range(stage + 1))
                exercise(tuple(range(n)), bad, stage, error_type, events)
            events = [(0, 1), (1, 1)] + [(s, 2) for s in range(stage + 1)]
            exercise((1,) * 1300 + (2, 3), 2, stage, error_type, events)
            # Only the intermediate repeats. The next new group fails.
            events = [(0, 0), (1, 0)] + [(0, n) for n in range(1, 501)]
            if stage:
                events.append((1, 1))
            exercise(tuple(range(502)), 1 if stage else 500, stage, error_type,
                     events, lambda x: x // 500)


if __name__ == "__main__":
    examples()
    transitions()
    mixed_types()
    failures()
    print("Ordered two-stage checks passed.")
