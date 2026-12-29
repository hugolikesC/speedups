"""Compare values, precise types and the order of real callback evaluations."""

import candidate


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for left, right in zip(actual, expected):
            same(left, right)
    else:
        assert actual == expected


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    actual = candidate.run(prepare, finish, items)
    same(actual, expected)
    return actual


def examples():
    def zone(code):
        return code.partition("/")[0].upper()

    def shelf(area):
        return {"WEST": "rack 4", "EAST": "rack 1"}[area]

    labels = ("west/03", "East/12", "WEST/15", "east/01")
    same(candidate.run(zone, shelf, labels), ("rack 4", "rack 1", "rack 4", "rack 1"))
    same(candidate.run(zone, shelf, ()), ())
    same(candidate.run(zone, shelf, labels[:1]), ("rack 4",))
    same(candidate.run(zone, shelf, labels * 200), ("rack 4", "rack 1", "rack 4", "rack 1") * 200)

    ids = tuple(range(9200))
    compare(lambda x: x - 5600, lambda x: (x * x, str(x)), ids)
    # Keep enough hits for the monitored path while filling the entire table.
    compare(lambda x: (x // 2) % 4207, lambda x: -x, ids)
    for n in (1, 23, 24, 25, 159, 4096, 4097):
        row = ids[:n]
        compare(lambda x: x % 7, lambda x: x == 3, row + row[::-1] + row[:4])
    compare(lambda x: x[0], lambda x: x * 2, (b"a", b"b", b"c") * 1600)

    # Distinct raw inputs can have only two intermediates with colliding hashes.
    finished = []

    def resolve(x):
        finished.append(x)
        return None if x == -1 else False

    same(candidate.run(lambda x: -1 - x % 2, resolve, ids), (None, False) * (len(ids) // 2))
    assert finished == [-1, -2]
    same(candidate.run(lambda x: x, lambda x: x, (-1, -2) * 30), (-1, -2) * 30)

    touched = []

    def record(x):
        touched.append(x)
        return x % 3

    raw = (5, 2, 5, 4, 3) * 50
    same(candidate.run(record, str, raw), ("2", "2", "2", "1", "0") * 50)
    assert touched == [5, 2, 4, 3]
    touched.clear()
    same(candidate.run(record, bool, raw), (True, True, True, True, False) * 50)
    assert touched == [5, 2, 4, 3]
    for period in range(1, 17):
        touched.clear()
        pattern = tuple(range(period))
        reply = candidate.run(record, str, pattern * 30)
        same(reply, tuple(str(x % 3) for x in pattern) * 30)
        assert touched == list(pattern)


def forbidden(*args):
    raise AssertionError("inspected an opaque object or its class")


class Meta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class SpecialInt(int, metaclass=Meta):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class SpecialText(str, metaclass=Meta):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class SpecialBytes(bytes, metaclass=Meta):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Opaque(metaclass=Meta):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __str__ = __repr__ = __bool__ = __iter__ = forbidden


def mixed():
    opaque = Opaque()
    bad = (opaque, SpecialInt(1), SpecialText("x"), SpecialBytes(b"x"), (opaque,))
    choices = (0, False, 0.0, -0.0, 1, True, "x", b"x", None) + bad

    def typed(x):
        kind = type(x)
        if kind is bool or kind is int or kind is str or kind is bytes:
            return x
        if kind is float:
            return x.hex()
        if kind is SpecialInt:
            return "subclass"
        return None

    compare(lambda x: x, typed, choices * 45)
    compare(lambda x: x, typed, (1,) * 80 + choices + (1,) * 40)
    compare(lambda x: x, typed, (b"x",) * 80 + ("x",) + (b"x",) * 80)
    compare(lambda x: x, typed, (1,) * 95 + (SpecialInt(1),) + (1,) * 80)
    compare(lambda i: choices[i % len(choices)], typed, tuple(range(1000)))
    # Mix text and bytes with equal content in a hot intermediate table.
    comparable = ("x", b"x", 0, 1, -1, -2, True, False)
    compare(lambda i: comparable[i % 8], typed, tuple(range(700)))

    for value in bad + (False, 1.0, None):
        log = []

        def prepare(x):
            log.append("p")
            return x

        def finish(x):
            log.append("f")
            return opaque

        result = candidate.run(prepare, finish, (value,) * 80)
        assert log == ["p", "f"] * 80
        assert type(result) is tuple and len(result) == 80
        assert all(type(x) is Opaque for x in result)

    # Neither an index hit nor raw expansion can inspect the saved answer.
    for rows in ((4,) * 200, tuple(range(300))):
        result = candidate.run(lambda x: x % 2, lambda x: opaque, rows)
        assert len(result) == len(rows) and all(type(x) is Opaque for x in result)


def errors():
    for size, at in ((1, 0), (10, 9), (140, 0), (140, 15), (140, 16),
                     (140, 46), (140, 47), (140, 112), (140, 139)):
        prefix = tuple(range(size))
        for items in (prefix, prefix + (0,) * 25):
            for stage in ("p", "f"):
                for error in (StopIteration, KeyError, ValueError):
                    log = []

                    def prepare(x):
                        log.append(("p", x))
                        if x == at and stage == "p":
                            raise error("prepare")
                        return x

                    def finish(x):
                        log.append(("f", x))
                        if x == at and stage == "f":
                            raise error("finish")
                        return x

                    expected = [(part, i) for i in range(at) for part in ("p", "f")]
                    expected.append(("p", at))
                    if stage == "f":
                        expected.append(("f", at))
                    try:
                        candidate.run(prepare, finish, items)
                    except Exception as caught:
                        wanted = RuntimeError if error is StopIteration else error
                        assert type(caught) is wanted
                        assert log == expected
                    else:
                        raise AssertionError("callback failure was lost")

    # A new intermediate after a run of hits must still execute its finish.
    trace = []

    def fold(x):
        trace.append(("p", x))
        return 42 if x == 81 else x % 2

    def lookup(x):
        trace.append(("f", x))
        return {0: False, 1: None}[x]

    try:
        candidate.run(fold, lookup, tuple(range(200)))
    except KeyError as caught:
        assert caught.args == (42,)
        assert trace[-2:] == [("p", 81), ("f", 42)]
    else:
        raise AssertionError("finish lookup failure was lost")


if __name__ == "__main__":
    examples()
    mixed()
    errors()
