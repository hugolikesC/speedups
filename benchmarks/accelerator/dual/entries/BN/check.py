"""Check values, type isolation, reuse and strict callback ordering."""

import candidate


def identity(value):
    return value


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert actual == expected


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    exact(candidate.run(prepare, finish, items), expected)


def forbidden(*args):
    raise AssertionError("unexpected operation")


class StrictMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=StrictMeta):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __lt__ = __bool__ = forbidden
    __repr__ = __str__ = __int__ = __iter__ = forbidden


class Number(int, metaclass=StrictMeta):
    __eq__ = __ne__ = __hash__ = __bool__ = __int__ = forbidden


class Word(str, metaclass=StrictMeta):
    __eq__ = __ne__ = __hash__ = __bool__ = __str__ = forbidden


class Label(bytes, metaclass=StrictMeta):
    __eq__ = __ne__ = __hash__ = __bool__ = __bytes__ = forbidden


def describe(x):
    t = type(x)
    if t is Number:
        return "subnumber"
    if t is Word:
        return "subword"
    if t is Label:
        return "sublabel"
    if t is Opaque:
        return "opaque"
    if t is float:
        return x.hex()
    return x


def examples():
    rows = (b"bin3/blue", b"bin7/ochre", b"bin5/blue", b"bin7/ochre")

    def shade(row):
        return row.split(b"/")[1]

    def title(name):
        return name.decode("ascii").title()

    expected = ("Blue", "Ochre", "Blue", "Ochre")
    exact(candidate.run(forbidden, forbidden, ()), ())
    exact(candidate.run(shade, title, rows[:1]), ("Blue",))
    exact(candidate.run(shade, title, rows * 300), expected * 300)
    exact(candidate.run(shade, bytes.upper, rows * 300),
          (b"BLUE", b"OCHRE", b"BLUE", b"OCHRE") * 300)


def mixed():
    unusual = (True, 1.0, False, -0.0, 0.0, None, Opaque(), Number(1), Word("x"), Label(b"x"))
    events = []

    def start(x):
        events.append("prepare")
        return x

    def end(x):
        events.append("finish")
        return describe(x)

    compare(identity, describe, unusual)
    result = candidate.run(start, end, unusual * 70)
    exact(result, tuple(map(describe, unusual)) * 70)
    assert events == ["prepare", "finish"] * (70 * len(unusual))

    values = (1, True, 1.0, Number(1), 1, b"x", "x", Word("x"), Label(b"x"), 0, False) + unusual
    compare(identity, describe, values * 180)
    compare(lambda i: i % 2 if i < 40 else values[i % len(values)], describe, tuple(range(1500)))
    compare(identity, describe, (b"x",) * 32 + values * 50)
    compare(lambda i: 1, lambda x: (None, False, 0, ()), unusual * 40)
    outputs = candidate.run(identity, lambda _: Opaque(), (3, 9, 3) * 150)
    assert type(outputs) is tuple and len(outputs) == 450
    assert all(type(x) is Opaque for x in outputs)


def traffic():
    # Each unique input and each unique intermediate must be visited in order.
    events = []

    def prepare(x):
        events.append(2 * x)
        return x - 7

    def finish(y):
        events.append(2 * (y + 7) + 1)
        return y * y

    distinct = tuple(range(11000))
    exact(candidate.run(prepare, finish, distinct), tuple((i - 7) ** 2 for i in distinct))
    assert events == list(range(2 * len(distinct)))

    completed = []

    def format_band(band):
        completed.append(band)
        return (None, False, 0, b"", "")[band]

    mapped = candidate.run(lambda i: i % 5, format_band, distinct)
    exact(mapped, (None, False, 0, b"", "") * (len(distinct) // 5))
    assert completed[:5] == list(range(5)) and len(completed) < len(distinct)

    # Exercise both capacity boundaries with local repetitions.
    compare(identity, str, tuple(i // 2 for i in distinct))
    compare(lambda i: i // 2, str, distinct)
    assert hash(-1) == hash(-2)
    collisions = (-1, -2, -2, -1, 1 << 147, -(1 << 147))
    compare(identity, str, collisions * 1000)
    compare(lambda i: collisions[i % 6], str, distinct)
    compare(abs, lambda x: x % 11, distinct[:500] + collisions * 500 + distinct[500:])


def error_checks():
    for prefix, projection in (
        ((), identity),
        (tuple(range(18)), identity),
        (tuple(range(43)), identity),
        (tuple(range(43)), lambda x: 0),
        ((9,) * 43, identity),
        (tuple(range(8)) * 6, lambda x: x % 2),
    ):
        for failure in (KeyError, ValueError, StopIteration):
            for phase in ("prepare", "finish"):
                trace = []
                error = failure("bad item")

                def prepare(x):
                    trace.append(("prepare", x))
                    if x == -1 and phase == "prepare":
                        raise error
                    return x if x < 0 else projection(x)

                def finish(value):
                    trace.append(("finish", value))
                    if value == -1:
                        raise error
                    return value

                try:
                    candidate.run(prepare, finish, prefix + (-1, -2))
                except Exception as exc:
                    if failure is StopIteration:
                        assert type(exc) is RuntimeError
                    else:
                        assert exc is error
                    assert trace[-1] == (phase, -1)
                    if phase == "finish":
                        assert trace[-2] == ("prepare", -1)
                    assert ("prepare", -2) not in trace
                else:
                    raise AssertionError("callback failure was swallowed")


if __name__ == "__main__":
    examples()
    mixed()
    traffic()
    error_checks()
