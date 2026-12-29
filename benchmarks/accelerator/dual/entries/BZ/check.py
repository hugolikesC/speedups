"""Differential tests and explicit checks on the order of callback errors."""

import candidate


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    got = candidate.run(prepare, finish, items)
    assert type(got) is tuple and len(got) == len(expected)
    for actual, wanted in zip(got, expected):
        assert type(actual) is type(wanted)
        assert actual == wanted


def hand():
    colors = {"oat": (222, 211, 175), "lake": (0, 81, 132)}
    samples = (b"oat/19", b"lake/04", b"oat/71")

    def paint(record):
        return record.partition(b"/")[0].decode("ascii")

    answer = candidate.run(paint, colors.__getitem__, samples)
    assert answer == ((222, 211, 175), (0, 81, 132), (222, 211, 175))
    compare(paint, colors.__getitem__, samples * 100)
    compare(paint, colors.__getitem__, samples[:1])
    compare(forbidden, forbidden, ())


def workloads():
    unique = tuple(range(9000))
    compare(lambda x: x - 5000, lambda y: y // 11, unique)

    # Every input is new. The second function should need just the eight names.
    events = []

    def name(x):
        events.append(("prepare", x))
        return str(x % 8)

    def expand(s):
        events.append(("finish", s))
        return "color " + s

    got = candidate.run(name, expand, unique)
    assert got == tuple("color " + str(x % 8) for x in unique)
    expected = []
    for x in unique:
        expected.append(("prepare", x))
        if x < 8:
            expected.append(("finish", str(x)))
    assert events == expected

    # Input hits dominate at first. Later, new input keys share old names.
    names = []

    def render(key):
        names.append(key)
        return key.upper()

    samples = (0, 1, 2, 3) * 100 + tuple(range(1000, 2000))
    colors = ("red", "blue", "gold")
    labels = candidate.run(lambda i: colors[i % 3], render, samples)
    assert labels == tuple(colors[i % 3].upper() for i in samples)
    assert names == list(colors)

    phase = (0, 1) * 100 + tuple(range(2, 5400)) + tuple(range(80)) * 40
    convert = lambda y: (False, 0, None, b"ok", "ok")[y % 5]
    compare(lambda x: x, convert, phase)
    compare(phase.__getitem__, convert, tuple(range(len(phase))))
    compare(lambda x: str(x % 256), int, unique[:8192])
    compare(lambda x: x % 6, lambda y: -y, unique)
    compare(lambda x: x % 6, lambda y: y + 20, unique)
    compare(lambda x: x % 7, lambda y: y * 10, tuple(i % 9 for i in unique))
    colliding = (-1, -2) + tuple(i * (2**61 - 1) for i in range(-6, 7))
    compare(lambda x: x, lambda y: y + 1, colliding * 120)
    compare(lambda i: colliding[i % len(colliding)], abs, unique)


def forbidden(*args):
    raise AssertionError("unsupported value inspected")


class HostileType(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Opaque(metaclass=HostileType):
    __slots__ = ()
    __hash__ = None
    __getattribute__ = __eq__ = __ne__ = __str__ = __repr__ = __bool__ = forbidden


class Number(int):
    __hash__ = __eq__ = __ne__ = __int__ = __index__ = forbidden


class Text(str):
    __hash__ = __eq__ = __ne__ = __str__ = __bool__ = forbidden


class Data(bytes):
    __hash__ = __eq__ = __ne__ = __bytes__ = __bool__ = forbidden


def tag(x):
    for number, cls in enumerate((int, float, bool, str, bytes, type(None),
                                  Opaque, Number, Text, Data, tuple)):
        if type(x) is cls:
            return number
    raise AssertionError("unknown test type")


def mixed():
    extra = (True, 1, 1.0, False, 0, "a", b"a", Opaque(), None, Number(1),
             Text("a"), Data(b"a"), (Opaque(),))
    for start in (1, "a", b"a", Opaque()):
        batch = (start,) * 160 + extra * 30
        compare(tag, str, batch)
        compare(batch.__getitem__, tag, tuple(range(len(batch))))
    compare(lambda x: x, tag, extra * 100)
    for n in (1, 23, 24, 25, 127, 255, 256, 257, 513):
        compare(lambda x: extra[x % len(extra)], tag, tuple(range(n)))
    phase = (1,) * 100 + tuple(range(1000)) + (1,) * 100
    compare(lambda x: extra[x % len(extra)] if x < 200 else x, tag, phase)
    # No equality or truth check on an opaque cached result is legal.
    opaque = Opaque()
    result = candidate.run(lambda i: i % 2, lambda x: opaque, tuple(range(500)))
    assert len(result) == 500 and all(type(x) is Opaque for x in result)


def failure(batch, point, project, stage, error):
    log = []

    def first(x):
        log.append(("p", x))
        if x == point:
            if stage == "p":
                raise error
            return -1
        return project(x)

    def last(y):
        log.append(("f", y))
        if y == -1:
            raise error
        return y * 2

    try:
        candidate.run(first, last, batch)
    except Exception as actual:
        if type(error) is StopIteration:
            assert type(actual) is RuntimeError
        else:
            assert actual is error
    else:
        raise AssertionError("lost callback exception")
    if stage == "p":
        assert log[-1] == ("p", point)
    else:
        assert log[-2:] == [("p", point), ("f", -1)]
    assert log.count(("p", point)) == 1
    assert ("p", 99999) not in log


def errors():
    # Exercise short jobs, the prefix, the direct gap and tail, and both tables.
    for prefix, project in (
        ((0, 1), int), ((0, 1, 2), int), (tuple(range(35)), int),
        (tuple(range(102)), int),
        (tuple(range(400)), int), ((0, 1) * 250, int),
        (tuple(range(500)), lambda x: x % 4),
        ((0, 1) * 150 + tuple(range(2, 60)), int),
        (tuple(range(350)), lambda x: x % 4 if x < 180 else x),
    ):
        tail = () if len(prefix) == 2 else tuple(range(1000, 1300))
        batch = prefix + (99998, 99999) + tail
        for stage in ("p", "f"):
            for error in (KeyError("application"), ValueError("invalid"), StopIteration()):
                failure(batch, 99998, project, stage, error)


if __name__ == "__main__":
    hand()
    workloads()
    mixed()
    errors()
    print("All checks passed")
