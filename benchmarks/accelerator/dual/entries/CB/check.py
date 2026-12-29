"""Synthetic checks for strict stage order and value-safe reuse."""

import candidate


def exact(got, expected):
    assert type(got) is tuple and len(got) == len(expected)
    for actual, wanted in zip(got, expected):
        assert type(actual) is type(wanted) and actual == wanted


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    exact(candidate.run(prepare, finish, items), expected)


def identity(x):
    return x


def worked():
    # Paper drawer numbers are zero-based, with ten drawers per shelf.
    def drawer(record):
        return int(record.partition("/")[0])

    def location(number):
        shelf, offset = divmod(number, 10)
        return chr(65 + shelf) + str(offset + 1)

    records = ("14/matte", "07/linen", "14/linen")
    exact(candidate.run(drawer, location, ()), ())
    exact(candidate.run(drawer, location, records[:1]), ("B5",))
    exact(candidate.run(drawer, location, records * 70), ("B5", "A8", "B5") * 70)


def populations():
    numbers = tuple(range(10001))
    compare(lambda i: i + 3, lambda x: -x * x, numbers)
    compare(lambda i: i % 512, lambda x: str(x + 7), numbers)
    compare(lambda i: i if i < 600 else i % 3, str, numbers)
    compare(lambda i: i % 5 if i < 800 else i, str, numbers)
    compare(bytes.lower, bytes.upper, (b"K", b"k", b"W", b"f") * 2300)
    assert hash(-1) == hash(-2)
    colliding = (-1, -2, 1 << 200, -(1 << 140), 0) * 100
    compare(identity, str, colliding)
    compare(lambda i: colliding[i % 5], str, numbers)
    for n in (15, 16, 63, 64, 65, 511, 512, 513, 4095, 4096, 4097):
        compare(lambda i: i % 4, lambda x: (False, 0, None, True)[x], numbers[:n])

    # Observe calls without changing their results. Every input is distinct.
    prepared, finished = [], []

    def prepare(number):
        prepared.append(number)
        return number % 7

    def finish(number):
        finished.append(number)
        return number + 100

    items = numbers[:1600]
    expected = tuple(i % 7 + 100 for i in items)
    for _ in range(2):
        exact(candidate.run(prepare, finish, items), expected)
        assert tuple(prepared) == items
        assert tuple(finished) == tuple(range(7))
        prepared.clear()
        finished.clear()


def forbidden(*args):
    raise AssertionError("unexpected value inspection")


class HostileType(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Number(int, metaclass=HostileType):
    __hash__ = __eq__ = __ne__ = __bool__ = __int__ = forbidden


class Text(str, metaclass=HostileType):
    __hash__ = __eq__ = __ne__ = __bool__ = __str__ = forbidden


class Blob(bytes, metaclass=HostileType):
    __hash__ = __eq__ = __ne__ = __bool__ = __bytes__ = forbidden


class Opaque(metaclass=HostileType):
    __hash__ = None
    __eq__ = __ne__ = __bool__ = __repr__ = __getattribute__ = forbidden


class Echo:
    __getattribute__ = forbidden

    def __call__(self, item):
        return item


def mixed():
    kinds = (int, bool, float, bytes, str, Number, Blob, Text, Opaque, tuple)
    values = (1, True, 1.0, b"same", "same", Number(1), Blob(b"same"),
              Text("same"), Opaque(), (Opaque(),))

    def tag(value):
        for i, kind in enumerate(kinds):
            if type(value) is kind:
                return i
        raise AssertionError

    exact(candidate.run(Echo(), tag, values * 70), tuple(range(10)) * 70)
    compare(lambda i: values[i % 10], tag, tuple(range(1500)))
    compare(tag, identity, values * 100)
    # Ineligible objects must also be safe as final results in either table.
    result = candidate.run(lambda i: i % 3, lambda x: Opaque(), (1, 2, 3, 4) * 100)
    assert type(result) is tuple and len(result) == 400 and all(type(x) is Opaque for x in result)

    unsupported = (True, False, None, 0.0) + values[5:]
    events = []

    def receive(item):
        events.append("prepare")
        return item

    def complete(value):
        events.append("finish")
        return None

    records = unsupported * 90
    exact(candidate.run(receive, complete, records), (None,) * len(records))
    assert events == ["prepare", "finish"] * len(records)


def errors(length, position, stage, exception, repeated=False):
    events = []
    problem = exception("callback error")

    def prepare(x):
        events.append(("prepare", x))
        if x == position and stage == "prepare":
            raise problem
        return x

    def finish(x):
        events.append(("finish", x))
        if x == position and stage == "finish":
            raise problem
        return x

    expected = RuntimeError if exception is StopIteration else exception
    items = tuple(range(length))
    if repeated:
        items = items[:position] * 40 + items[position:]
    try:
        candidate.run(prepare, finish, items)
    except expected as error:
        if exception is not StopIteration:
            assert error is problem
    else:
        raise AssertionError("lost callback error")
    wanted = [(name, x) for x in range(position) for name in ("prepare", "finish")]
    wanted.append(("prepare", position))
    if stage == "finish":
        wanted.append(("finish", position))
    assert events == wanted


if __name__ == "__main__":
    worked()
    populations()
    mixed()
    for error_type in (KeyError, StopIteration, ValueError):
        for phase in ("prepare", "finish"):
            errors(4, 2, phase, error_type, repeated=True)
            for length, position in ((1, 0), (72, 11), (600, 170), (600, 520), (4098, 4096)):
                errors(length, position, phase, error_type)
