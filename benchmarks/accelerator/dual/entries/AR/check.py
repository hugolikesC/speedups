"""Independent results and callback traces for two-stage mapping."""

import candidate


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    actual = candidate.run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b


def examples():
    # A workshop stores parts in trays of four, keeping each order separate.
    rows = ("oak/9", "pine/4", "oak/9", "ash/0", "elm/9")
    assert candidate.run(lambda s: int(s.split("/")[1]), lambda n: (n + 3) // 4,
                         rows) == (3, 1, 3, 0, 3)
    compare(abs, str, ())
    compare(abs, str, (-3,))
    compare(abs, str, tuple(range(-10000, 0)))

    keys = tuple(range(10000))
    compare(lambda i: i % 3, lambda x: (False, None, 0)[x], keys)
    compare(lambda i: b"one" if i < 110 else bytes((i % 11,)), bytes.hex, keys)
    compare(lambda i: str(i % 2) if i < 110 else str(i), str.upper, keys)
    compare(int, abs, tuple(str(i % 109) for i in keys))
    compare(len, str, (b"x", b"abcd", b"z") * 3000)
    # Distinct integers can share a hash on CPython.
    assert hash(-1) == hash(-2)
    collisions = (-1, -2, 0, 1 << 190, -(1 << 201))
    compare(abs, str, collisions * 170)
    compare(lambda i: collisions[i % len(collisions)], str, keys)
    compare(str, len, (2,) * 4096 + (3,) * 4096 + (4,) * 7)


def transitions():
    # Exercise short tails, mixed stage types, and duplicate inputs whose
    # distinct count lies on either side of the grouping threshold.
    atoms = (0, False, 0.0, "x", b"x", 1, True, 1.0, None)
    for n in (15, 16, 17, 63, 64, 65, 4095, 4096, 4097):
        for distinct in (2, 16, 7 * n // 8, 7 * n // 8 + 1, n):
            rows = tuple(i % distinct for i in range(n))
            compare(lambda i: atoms[i % len(atoms)], lambda key: key, rows)
            compare(lambda i: i % 4, lambda key: atoms[key], rows[::-1])


def traces():
    events = []

    def prepare(x):
        events.append(("prepare", x))
        return x % 3

    def finish(x):
        events.append(("finish", x))
        return x + 9

    for _ in range(2):
        events.clear()
        assert candidate.run(prepare, finish, (5,) * 9000) == (11,) * 9000
        assert events == [("prepare", 5), ("finish", 2)]

    events.clear()
    repeated = (2, 3, 4, 2) * 200
    assert candidate.run(prepare, finish, repeated) == (11, 9, 10, 11) * 200
    assert events == [("prepare", 2), ("finish", 2), ("prepare", 3),
                      ("finish", 0), ("prepare", 4), ("finish", 1)]

    events.clear()
    distinct = tuple(range(4096))
    assert candidate.run(prepare, finish, distinct) == tuple(i % 3 + 9 for i in distinct)
    assert [x for name, x in events if name == "prepare"] == list(distinct)
    assert [x for name, x in events if name == "finish"] == [0, 1, 2]


def forbidden(*args):
    raise AssertionError("inspected an opaque value")


class HostileType(type):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Opaque(metaclass=HostileType):
    __hash__ = None
    __eq__ = __ne__ = __repr__ = __str__ = __bool__ = __len__ = forbidden


class Number(int, metaclass=HostileType):
    __eq__ = __ne__ = __hash__ = __int__ = __bool__ = forbidden


class Text(str, metaclass=HostileType):
    __eq__ = __ne__ = __hash__ = __str__ = __bool__ = forbidden


class Binary(bytes, metaclass=HostileType):
    __eq__ = __ne__ = __hash__ = __bytes__ = __bool__ = forbidden


def mixed():
    values = (1, True, 1.0, Number(1), "x", b"x", Binary(b"x"), Text("x"), Opaque())
    for start in (1, "x", b"x", Opaque()):
        items = (start,) * 90 + values * 100 + (start,)
        calls = []

        def finish(x):
            calls.append(type(x))
            return x

        result = candidate.run(lambda x: x, finish, items)
        assert type(result) is tuple and len(result) == len(items)
        assert all(type(y) is type(x) for x, y in zip(items, result))
        for kind in (bool, float, Number, Text, Binary, Opaque):
            assert sum(t is kind for t in calls) == sum(type(x) is kind for x in items)

    # The first hundred keys look identical. A late subclass must bypass reuse.
    for value, other in ((1, Number(1)), ("x", Text("x")), (b"x", Binary(b"x"))):
        items = (value,) * 100 + (other, value)
        result = candidate.run(lambda x: x, lambda x: x, items)
        assert type(result[-2]) is type(other)

    for rows in (tuple(range(512)), tuple(range(32)) * 16):
        result = candidate.run(lambda i: i % 3, lambda x: Opaque(), rows)
        assert len(result) == len(rows) and all(type(x) is Opaque for x in result)


def failure(items, target, stage, error, project):
    events = []
    problem = error("broken record")

    def prepare(x):
        events.append(("p", x))
        if x == target:
            if stage == "p":
                raise problem
            return -1
        return project(x)

    def finish(value):
        events.append(("f", value))
        if value == -1:
            raise problem
        return value

    try:
        candidate.run(prepare, finish, items)
    except Exception as exc:
        if error is StopIteration:
            assert type(exc) is RuntimeError
        else:
            assert exc is problem
    else:
        raise AssertionError("lost a callback exception")
    last = [("p", target)] if stage == "p" else [("p", target), ("f", -1)]
    assert events[-len(last):] == last
    assert events.count(("p", target)) == 1
    assert ("p", 99999) not in events
    if project is abs and items[:2] == (0, 1):
        assert events[:-len(last)] == [
            event for i in range(target) for event in (("p", i), ("f", i))
        ]


def errors():
    for error in (StopIteration, KeyError, ValueError):
        for stage in ("p", "f"):
            failure((7,) * 40, 7, stage, error, abs)
            failure((0, 1, 2, 99999), 2, stage, error, abs)
            failure((3, 2, 3, 8, 99999) * 100, 8, stage, error, abs)
            for project in (abs, lambda x: 4, lambda x: x % 3):
                for target in (0, 2, 91, 4095):
                    failure(tuple(range(4096)) + (99999,), target, stage, error, project)


if __name__ == "__main__":
    examples()
    transitions()
    traces()
    mixed()
    errors()
    print("All two-stage checks passed")
