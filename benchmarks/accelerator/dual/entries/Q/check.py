"""Direct comparisons, ordering checks and values that reject inspection."""

import sys
import candidate


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for found, wanted in zip(actual, expected):
            same(found, wanted)
    else:
        assert actual == expected


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    same(candidate.run(prepare, finish, items), expected)


def simple():
    def shelf(record):
        return record.partition("/")[0]

    def title(name):
        return name.replace("-", " ").title()

    rows = ("hand-tools/4", "clips/1", "hand-tools/9")
    wanted = ("Hand Tools", "Clips", "Hand Tools")
    same(candidate.run(shelf, title, rows), wanted)
    same(candidate.run(shelf, title, ()), ())
    same(candidate.run(shelf, title, rows[:1]), wanted[:1])
    compare(shelf, title, rows * 2100)
    compare(abs, lambda x: x * 3, tuple(range(10007)))
    compare(lambda x: x % 128, lambda x: -x, tuple(range(1024)))
    compare(lambda x: x % 4, lambda x: (None, False, 0, True)[x], tuple(range(1024)))
    compare(lambda x: x[-1:], bytes.upper, (b"end", b"start") * 2300)
    for n in (31, 32, 33, 63, 64, 511, 512, 513, 4095, 4096, 4097):
        compare(lambda x: x % 17, lambda x: x - 2**130, tuple(range(n)))


def order():
    events = []

    def prepare(x):
        events.append(("p", x))
        return x // 4

    def finish(x):
        events.append(("f", x))
        return x * 3

    rows = tuple(range(512))
    wanted = []
    for i in rows:
        wanted.append(("p", i))
        if i % 4 == 0:
            wanted.append(("f", i // 4))
    for _ in range(2):
        events.clear()
        same(candidate.run(prepare, finish, rows), tuple(3 * (i // 4) for i in rows))
        assert events == wanted

    events.clear()
    same(candidate.run(prepare, finish, (8, 0, 4) * 100), (6, 0, 3) * 100)
    assert events == [("p", 8), ("f", 2), ("p", 0), ("f", 0), ("p", 4), ("f", 1)]


def forbidden(*args, **kwargs):
    raise AssertionError("unexpected inspection of an unsupported value")


class Meta(type):
    __hash__ = __eq__ = __ne__ = __bool__ = forbidden


class Opaque(metaclass=Meta):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __bool__ = __len__ = __str__ = __repr__ = forbidden


class Number(int):
    __eq__ = __ne__ = __bool__ = __hash__ = __int__ = forbidden


class Name(str):
    __eq__ = __ne__ = __hash__ = __len__ = __str__ = forbidden


def describe(value):
    kind = type(value)
    if kind is int:
        return 0, value
    if kind is str:
        return 1, value
    if kind is bytes:
        return 2, value
    if kind is bool:
        return False
    if kind is float:
        return None
    return 0


def mixed():
    opaque = Opaque()
    palette = (1, True, 1.0, Number(1), b"rack", "rack", Name("rack"),
               0, False, 0.0, "", b"", opaque, (opaque,), b"rack", 1)
    compare(lambda x: x, describe, palette * 100)
    compare(lambda i: palette[i % len(palette)], describe, tuple(range(2048)))
    compare(describe, lambda x: x, (opaque,) * 80)
    compare(lambda x: x, describe, (1,) * 1023 + (Number(1),))
    compare(lambda x: x, describe, ("rack",) * 1023 + (b"rack",))
    phases = (b"rack", "rack", Name("rack"), opaque, 1, True, 1.0, b"rack")
    compare(lambda x: phases[x // 256], describe, tuple(range(2048)))
    values = candidate.run(lambda x: x % 3, lambda x: opaque, tuple(range(600)))
    assert type(values) is tuple and len(values) == 600
    assert all(type(value) is Opaque for value in values)
    modulus = sys.hash_info.modulus
    keys = tuple(i * modulus for i in range(-8, 9)) + (-1, -2)
    compare(lambda x: x, describe, keys * 150)
    compare(lambda i: keys[i % len(keys)], describe, tuple(range(2500)))


def failures():
    # Exercise direct, indexed, gap and tail calls at both stages.
    for rows, where in (((0,), 0), ((0, 1, 2) * 200, 1),
                        (tuple(range(1024)), 3), (tuple(range(1024)), 90),
                        (tuple(range(1024)), 260), (tuple(range(1024)), 1000),
                        (tuple(range(4097)), 4096)):
        for stage in ("p", "f"):
            for error in (KeyError(where), ValueError(where), StopIteration(where)):
                events = []

                def prepare(x):
                    events.append(("p", x))
                    if stage == "p" and x == where:
                        raise error
                    return x

                def finish(x):
                    events.append(("f", x))
                    if stage == "f" and x == where:
                        raise error
                    return None

                try:
                    candidate.run(prepare, finish, rows)
                except Exception as exc:
                    if type(error) is StopIteration:
                        assert type(exc) is RuntimeError
                    else:
                        assert exc is error
                else:
                    raise AssertionError("callback exception lost")
                expected = [(s, x) for x in range(where) for s in ("p", "f")]
                expected.append(("p", where))
                if stage == "f":
                    expected.append(("f", where))
                assert events == expected


if __name__ == "__main__":
    simple()
    order()
    mixed()
    failures()
