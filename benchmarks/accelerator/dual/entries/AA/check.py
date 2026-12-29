"""Ordered differential checks, including cold transitions and callback errors."""

from sys import hash_info

from candidate import run


def identity(value):
    return value


def check(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    actual = run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want


def forbidden(*args):
    raise AssertionError("unsupported object was inspected")


class Guard(type):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Opaque(metaclass=Guard):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __lt__ = __repr__ = __str__ = __bool__ = forbidden


class Number(int, metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __int__ = __bool__ = forbidden


class Text(str, metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __str__ = __bool__ = forbidden


class Binary(bytes, metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __bytes__ = __bool__ = forbidden


def cartons():
    # The row number is unique. A carton holds four units.
    amounts = (9, 5, 9, 0, 4, 5) * 80
    items = tuple(enumerate(amounts))
    expected = (3, 2, 3, 0, 1, 2) * 80
    for _ in range(2):
        prepared, finished = [], []

        def count(row):
            prepared.append(row[0])
            return row[1]

        def pack(units):
            finished.append(units)
            return (units + 3) // 4

        assert run(count, pack, items) == expected
        assert prepared == list(range(len(items)))
        assert finished == [9, 5, 0, 4]


def traffic():
    check(identity, abs, ())
    check(abs, str, (-17,))
    check(identity, lambda x: x * 3, tuple(range(12000)))
    check(identity, abs, (-5,) * 9500)
    check(lambda i: i // 2, abs, tuple(range(10000)))
    values = (0, hash_info.modulus, -hash_info.modulus, -1, -2, 1 << 501)
    check(identity, lambda x: 11 - x, values * 200)
    check(lambda x: x % 4, lambda x: (None, False, 0, b"")[x], tuple(range(600)))
    # An uninterrupted sequence of misses can be followed by a hot region.
    for order in (tuple(range(512)) + (0, 1, 2, 3) * 128,
                  (0, 1, 2, 3) * 128 + tuple(range(512, 1024))):
        calls = []

        def finish(x):
            calls.append(x)
            return x + 1

        assert run(identity, finish, order) == tuple(x + 1 for x in order)
        assert calls == list(dict.fromkeys(order))


def mixed():
    other = (Opaque(), Number(1), Text("q"), Binary(b"q"), True, 1.0, None,
             (Opaque(),))
    items = ((1, "q", b"q") + other) * 100
    calls = []

    def finish(x):
        calls.append(x)
        return x

    answer = run(identity, finish, items)
    assert type(answer) is tuple and len(answer) == len(items)
    assert all(a is b for a, b in zip(answer, items))
    assert len(calls) == 3 + 100 * len(other)

    # Ineligible raw objects may share a valid intermediate. Results can
    # themselves be unhashable objects that reject truth and equality tests.
    marker = Opaque()
    outputs = run(lambda x: 7, lambda x: marker, other * 40)
    assert len(outputs) == 40 * len(other) and all(x is marker for x in outputs)


def equal_text_and_bytes():
    calls = []

    def prepare(i):
        text = "bin " + str(i % 3)
        return text.encode("ascii") if i % 2 else text

    def finish(key):
        calls.append(key)
        if type(key) is bytes:
            return False
        return None

    result = run(prepare, finish, tuple(range(240)))
    assert len(result) == 240
    assert all(x is (False if i % 2 else None) for i, x in enumerate(result))
    assert calls == [prepare(i) for i in range(6)]


def failure(n, position, stage, error):
    events = []

    def prepare(i):
        events.append(2 * i)
        if stage == 0 and i == position:
            raise error
        return i

    def finish(i):
        events.append(2 * i + 1)
        if stage == 1 and i == position:
            raise error
        return i

    try:
        run(prepare, finish, tuple(range(n)))
    except RuntimeError as caught:
        assert type(error) is StopIteration and type(caught) is RuntimeError
    except (KeyError, ValueError) as caught:
        assert caught is error
    else:
        raise AssertionError("callback error was lost")
    assert events == list(range(2 * position + stage + 1))


def failures():
    # Both sides of the transitions between lookup and ordinary map.
    for n, positions in ((1, (0,)), (9, (8,)), (16, (0, 7, 8, 15)),
                         (1024, (0, 63, 64, 511, 512, 575, 576, 1023))):
        for pos in positions:
            for stage in (0, 1):
                for kind in (KeyError, ValueError, StopIteration):
                    failure(n, pos, stage, kind("stop"))

    events = []
    error = KeyError("missing rate")

    def prepare(i):
        events.append(("prepare", i))
        return 0 if i < 3 else i

    def finish(i):
        events.append(("finish", i))
        if i == 3:
            raise error
        return False

    try:
        run(prepare, finish, tuple(range(80)))
    except KeyError as caught:
        assert caught is error
    else:
        raise AssertionError("KeyError after reuse was lost")
    assert events == [("prepare", 0), ("finish", 0), ("prepare", 1),
                      ("prepare", 2), ("prepare", 3), ("finish", 3)]


if __name__ == "__main__":
    cartons()
    traffic()
    mixed()
    equal_text_and_bytes()
    failures()
