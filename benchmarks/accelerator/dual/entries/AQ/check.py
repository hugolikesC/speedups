"""Differential tests for the ordered two-stage map."""

import candidate


def exact(result, expected):
    assert type(result) is tuple and len(result) == len(expected)
    for actual, want in zip(result, expected):
        assert type(actual) is type(want) and actual == want


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    exact(candidate.run(prepare, finish, items), expected)


def shelf_labels():
    def aisle(tag):
        return tag.partition(b"/")[0]

    def sign(number):
        return b"Aisle " + number.zfill(2)

    boxes = (b"4/a", b"12/b", b"4/c", b"4/a")
    expected = (b"Aisle 04", b"Aisle 12", b"Aisle 04", b"Aisle 04")
    exact(candidate.run(aisle, sign, ()), ())
    exact(candidate.run(aisle, sign, boxes[:1]), expected[:1])
    exact(candidate.run(aisle, sign, boxes), expected)
    exact(candidate.run(aisle, sign, boxes * 1500), expected * 1500)


def ordered_reuse():
    events = []

    def prepare(x):
        events.append(("read", x))
        return x % 3

    def finish(x):
        events.append(("label", x))
        return (None, False, 0)[x]

    unique = tuple(range(300))
    doubled = tuple(x for x in unique for _ in range(2))
    expected = []
    for x in unique:
        expected.append(("read", x))
        if x < 3:
            expected.append(("label", x))
    for items in (unique, doubled, unique):
        events.clear()
        exact(candidate.run(prepare, finish, items),
              tuple((None, False, 0)[x % 3] for x in items))
        assert events == expected

    # The prefix is distinct. The second half reuses its labels.
    finished = []

    def record(x):
        finished.append(x)
        return -x

    items = tuple(range(4096))
    exact(candidate.run(lambda x: x % 128, record, items),
          tuple(-(x % 128) for x in items))
    assert len(finished) < len(items)


def forbidden(*args):
    raise AssertionError("inspected an unsupported value")


class StrictType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Special(int, metaclass=StrictType):
    __eq__ = __ne__ = __hash__ = __lt__ = __bool__ = forbidden
    __str__ = __repr__ = __int__ = forbidden


class Opaque(metaclass=StrictType):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __lt__ = __bool__ = __str__ = __repr__ = forbidden


def mixed():
    def describe(value):
        t = type(value)
        if t is str:
            return "text"
        if t is bytes:
            return b"bytes"
        if t is int:
            return 0
        if t is bool:
            return False
        if t is float:
            return None
        if t is Special:
            return 3
        return 4

    values = (1, True, "box", b"box", 1.0, Opaque(), Special(1))
    compare(lambda x: x, describe, values * 80)
    compare(lambda i: values[i % len(values)], describe, tuple(range(900)))
    compare(lambda x: x, describe, (1,) * 350 + (Special(1),) + (1,) * 350)
    compare(lambda x: x, describe, (Special(1),) * 100)
    compare(lambda x: x, describe, (Opaque(),) * 100)
    result = candidate.run(lambda x: x, lambda x: Opaque(), (1, 2, 1) * 2500)
    assert len(result) == 7500 and all(type(x) is Opaque for x in result)

    unsupported = (True, 1.0, Special(1), Opaque()) * 70
    visits = []

    def record(x):
        visits.append(type(x))
        return x

    exact(candidate.run(record, lambda x: describe(record(x)), unsupported),
          tuple(map(describe, unsupported)))
    assert len(visits) == 2 * len(unsupported)
    for i, kind in enumerate(visits):
        assert kind is type(unsupported[i // 2])


def distinct_and_repeated():
    for encode in (int, str, lambda x: str(x).encode("ascii")):
        items = tuple(encode(x) for x in range(10000))
        compare(lambda x: x, int, items)
        compare(lambda x: x, int, items[:31] * 400)
        compare(lambda x: x, int, (items[1],) * 5000)
        compare(lambda x: x, int, tuple(x for x in items for _ in range(2)))
        compare(lambda x: encode(x // 2), int, tuple(range(11000)))
    assert hash(-1) == hash(-2)
    collisions = (-2, -1, 2**260, -(2**250), 0)
    compare(lambda x: x, lambda x: x * 11, collisions * 850)
    compare(lambda x: collisions[x % 5], lambda x: x * 11, tuple(range(501)))


def failure(items, visited, stage, error):
    bad = visited[-1]
    events = []

    def prepare(x):
        events.append(("p", x))
        if stage == "p" and x == bad:
            raise error
        return x

    def finish(x):
        events.append(("f", x))
        if stage == "f" and x == bad:
            raise error
        return x

    try:
        candidate.run(prepare, finish, items)
    except Exception as caught:
        if isinstance(error, StopIteration):
            assert type(caught) is RuntimeError
        else:
            assert caught is error
    else:
        raise AssertionError("callback exception lost")
    expected = [(step, x) for x in visited for step in ("p", "f")]
    if stage == "p":
        expected.pop()
    assert events == expected


def errors():
    distinct = tuple(range(4096))
    for stage in ("p", "f"):
        for kind in (StopIteration, KeyError, ValueError):
            failure((5, 8, 6), (5, 8), stage, kind("tiny"))
            failure((9,) * 64, (9,), stage, kind("one key"))
            for i in (2, 501, 2057, 4095):
                failure(distinct, distinct[:i + 1], stage, kind("unique"))
            # The first cached key succeeds, then a new key reaches a callback.
            failure((3, 8) * 1024 + (8, 1, 7), (3, 8, 1), stage, kind("new key"))


if __name__ == "__main__":
    shelf_labels()
    ordered_reuse()
    mixed()
    distinct_and_repeated()
    errors()
    print("PASS")
