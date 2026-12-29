"""Functional checks for a two-stage map with local value reuse."""

import sys

import candidate


def exact(got, expected):
    assert type(got) is tuple and len(got) == len(expected)
    for a, b in zip(got, expected):
        assert type(a) is type(b) and a == b


def check_map(prepare, finish, items):
    exact(candidate.run(prepare, finish, items),
          tuple(finish(prepare(item)) for item in items))


def examples():
    # A sheet uses whole 8-pixel columns. Each column takes two grid units.
    def columns(pixels):
        return (pixels + 7) // 8

    def grid_units(count):
        return 2 * count

    items = (7, 8, 9, 24, 7, 18)
    exact(candidate.run(columns, grid_units, items), (2, 2, 4, 6, 2, 6))
    exact(candidate.run(columns, grid_units, ()), ())
    exact(candidate.run(columns, grid_units, (17,)), (6,))
    check_map(columns, grid_units, items * 1300)
    answers = (False, None, 0, b"", "", ())
    data = tuple(range(5000))
    exact(candidate.run(lambda i: i % 6, answers.__getitem__, data),
          tuple(answers[i % 6] for i in data))
    exact(candidate.run(lambda i: i % 6, str, data),
          tuple(str(i % 6) for i in data))


def forbidden(*args):
    raise AssertionError("inspected an opaque value or its type")


class Meta(type):
    __eq__ = __ne__ = __bool__ = __hash__ = forbidden


class Opaque(metaclass=Meta):
    __eq__ = __ne__ = __hash__ = __bool__ = __repr__ = __str__ = forbidden
    __lt__ = __gt__ = __index__ = __len__ = __getattribute__ = forbidden


class Unhashable(tuple):
    __hash__ = None
    __eq__ = __ne__ = forbidden


class Number(int, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __bool__ = __index__ = forbidden


class Text(str, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __bool__ = __str__ = forbidden


class Blob(bytes, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __bool__ = __bytes__ = forbidden


def tag(x):
    for i, t in enumerate((bool, float, type(None), Opaque, Unhashable,
                           Number, Text, Blob, int, str, bytes)):
        if type(x) is t:
            return i
    raise AssertionError("unexpected tag")


def mixed_values():
    opaque = Opaque()
    other = (True, 1.0, None, opaque, Unhashable((1,)), Number(1),
             Text("blue"), Blob(b"blue"))
    raw = other * 79
    events = []

    def first(x):
        events.append(("p", tag(x)))
        return x

    def second(x):
        events.append(("f", tag(x)))
        return tag(x)

    exact(candidate.run(first, second, raw), tuple(map(tag, raw)))
    assert events == [(stage, tag(x)) for x in raw for stage in ("p", "f")]

    mixed = (1, True, 1.0, "blue", b"blue", "blue", b"blue", 1) + other
    inputs = mixed * 300
    check_map(lambda x: x, tag, inputs)
    check_map(lambda x: tag(x), str, inputs)
    check_map(inputs.__getitem__, tag, tuple(range(len(inputs))))
    result = candidate.run(lambda x: x % 4, lambda x: opaque, tuple(range(5000)))
    assert type(result) is tuple and len(result) == 5000
    assert all(type(x) is Opaque for x in result)


def collisions():
    p = sys.hash_info.modulus
    keys = (0, p, -p, 2 * p, -1, -2, -1 - p, 3 * p, 1 << 257, -(1 << 257))
    check_map(lambda x: x, lambda x: 3 * x, keys * 500)
    check_map(lambda x: keys[x % len(keys)], str, tuple(range(8201)))
    check_map(lambda x: x, lambda x: x, (b"kit", "kit", "kit", b"kit") * 600)

    # A verified hit on zero can survive displacement of its table slot.
    stream = (0, 0, p, 0, -p, 0, 2 * p, 0) * 19
    seen = []

    def observe(value):
        seen.append(value)
        return value

    exact(candidate.run(observe, str, stream), tuple(map(str, stream)))
    assert seen.count(0) == 1
    seen.clear()
    exact(candidate.run(stream.__getitem__, observe, tuple(range(len(stream)))), stream)
    assert seen.count(0) == 1


def changes():
    distinct = tuple(range(10013))
    check_map(lambda x: x - 99, str, distinct)
    calls = []

    def remember(x):
        calls.append(x)
        return x

    # New repeated inputs arrive after a long stretch of distinct values.
    late = distinct + (-1,) * 1001
    exact(candidate.run(remember, str, late), tuple(map(str, late)))
    assert calls[:len(distinct)] == list(distinct)
    assert 0 < calls.count(-1) < 1001

    # Every input stays distinct. Only the intermediate starts to repeat.
    calls.clear()
    fresh = distinct + tuple(range(20000, 21001))

    def split(x):
        return x if x < 20000 else -1

    exact(candidate.run(split, remember, fresh), late)
    assert calls[:len(distinct)] == list(distinct)
    assert 0 < calls.count(-1) < 1001
    check_map(split, str, fresh[::-1])
    check_map(abs, str, late[::-1] + late)
    # A short repeated tail must still get a lookup opportunity.
    calls.clear()
    tail = distinct + (-2,) * 16
    exact(candidate.run(remember, abs, tail), tuple(map(abs, tail)))
    assert 0 < calls.count(-2) < 16
    for size in (0, 1, 15, 16, 17, 31, 32, 33, 255, 256, 257, 2047, 2048, 2049):
        source = tuple(i if (i // 73) % 2 else i % 5 for i in range(size))
        check_map(lambda i: i % 41, str, source)
        check_map(str, len, source[::-1])


def errors():
    # Distinct values force a callback for both stages until the exact failure.
    for n, where in ((1, 0), (9, 8), (32, 8), (300, 16), (300, 47),
                     (300, 48), (600, 221), (600, 599)):
        data = tuple(range(n))
        for stage in ("p", "f"):
            for kind in (KeyError, ValueError, StopIteration):
                raised = kind("application failure")
                events = []

                def first(i):
                    events.append(("p", i))
                    if stage == "p" and i == where:
                        raise raised
                    return i + 1

                def second(j):
                    events.append(("f", j - 1))
                    if stage == "f" and j - 1 == where:
                        raise raised
                    return -j

                try:
                    candidate.run(first, second, data)
                except Exception as error:
                    if kind is StopIteration:
                        assert type(error) is RuntimeError
                    else:
                        assert error is raised
                else:
                    raise AssertionError("exception lost")
                expected = [(s, i) for i in range(where) for s in ("p", "f")]
                expected.append(("p", where))
                if stage == "f":
                    expected.append(("f", where))
                assert events == expected

    # Both levels have reused answers by the time a new key fails.
    stream = (2, 2, -2, -2) * 20 + (7, 99)
    events = []
    failure = KeyError("uncached result")

    def finish(x):
        events.append(x)
        if x == 7:
            raise failure
        return x + 1

    try:
        candidate.run(abs, finish, stream)
    except KeyError as exc:
        assert exc is failure and events == [2, 7]
    else:
        raise AssertionError("lost KeyError after reuse")


if __name__ == "__main__":
    examples()
    mixed_values()
    collisions()
    changes()
    errors()
    print("Two-stage reuse checks passed.")
