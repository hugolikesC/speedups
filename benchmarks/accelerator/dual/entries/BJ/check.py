"""Differential checks plus explicit observation of callback order."""

from itertools import product
from sys import hash_info

from candidate import run


def verify(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    got = run(prepare, finish, items)
    assert type(got) is tuple and len(got) == len(expected)
    for actual, correct in zip(got, expected):
        assert type(actual) is type(correct) and actual == correct


def examples():
    def shelf(record):
        return record.partition("/")[0].upper()

    def label(code):
        return code[0] + "-" + code[1:].zfill(2)

    rows = ("a7/blue", "A7/gray", "b11/black", "a7/blue")
    assert run(shelf, label, rows) == ("A-07", "A-07", "B-11", "A-07")
    assert run(shelf, label, ()) == ()
    assert run(shelf, label, rows[:1]) == ("A-07",)
    verify(shelf, label, rows * 2500)
    verify(shelf, label, rows[:1] * 4097)


def collisions_and_boundaries():
    modulus = hash_info.modulus
    keys = (-1, -2) + tuple(i * modulus for i in range(-17, 18))
    verify(lambda x: -x, str, keys * 31)
    verify(lambda x: keys[x % len(keys)], abs, tuple(range(900)))
    for n in (1, 2, 7, 8, 9, 16, 33, 255, 4095, 4096, 4097, 8194):
        unique = tuple(range(n))
        verify(str, int, unique)
        verify(lambda x: bytes((x % 3,)), bytes.hex, unique)
        verify(lambda x: x % 2, lambda x: False if x else None, unique)
        verify(len, str, tuple(bytes((i % 7,)) for i in unique))
    cold = tuple(range(200))
    hot = (3, 5, 7, 11) * 300
    verify(str, int, cold + hot)
    verify(str, int, hot + cold)


def reject(*args):
    raise AssertionError("access to an opaque object")


class GuardedType(type):
    __eq__ = __ne__ = __bool__ = __hash__ = reject


class Opaque(metaclass=GuardedType):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __bool__ = __getattribute__ = __str__ = __repr__ = reject


class Number(int):
    __hash__ = __eq__ = __ne__ = __bool__ = __int__ = reject


class Text(str):
    __hash__ = __eq__ = __ne__ = __bool__ = __str__ = reject


class Binary(bytes):
    __hash__ = __eq__ = __ne__ = __bool__ = __bytes__ = reject


class Callback:
    __getattribute__ = __eq__ = __bool__ = __hash__ = reject

    def __call__(self, value):
        return value


def mixed():
    opaque = Opaque()
    kinds = (int, bool, float, str, bytes, Number, Text, Binary, Opaque, tuple)

    def code(value):
        for index, kind in enumerate(kinds):
            if type(value) is kind:
                return index
        raise AssertionError("unexpected type")

    data = (1, True, 1.0, "x", b"x", Number(1), Text("x"), Binary(b"x"), opaque, (opaque,))
    for i in range(len(data)):
        rotated = data[i:] + data[:i]
        verify(lambda x: x, code, rotated * 4)
        verify(code, str, rotated[:7])
        verify(lambda x: rotated[x % len(data)], code, tuple(range(100)))
    verify(lambda x: x, code, ("x",) * 70 + (b"x", opaque))
    verify(lambda x: x, code, (b"x",) * 70 + ("x", Binary(b"x")))
    for pair in product(data, repeat=2):
        verify(Callback(), code, pair)
        verify(lambda x: pair[x], code, (0, 1))
    for short in product(data[:5], repeat=3):
        verify(lambda x: x, code, short)
    for sample in ((opaque,) * 20, data, tuple(range(100)), (1, 2) * 60):
        got = run(lambda x: x, lambda x: opaque, sample)
        assert type(got) is tuple and len(got) == len(sample)
        assert all(type(value) is Opaque for value in got)


def order_and_reuse():
    events = []

    def split(value):
        events.append(("prepare", value))
        return value % 2

    def format_value(value):
        events.append(("finish", value))
        return None if value else False

    seen = [("prepare", 0), ("finish", 0), ("prepare", 1), ("finish", 1)]
    for _ in range(2):
        events.clear()
        answers = run(split, format_value, (0, 1, 2, 3) * 100)
        assert answers == (False, None) * 200
        assert events == seen + [("prepare", 2), ("prepare", 3)]
    for pair in ((0, 0), (0, 2)):
        events.clear()
        assert run(split, format_value, pair) == (False, False)
        assert events == seen[:2] + ([("prepare", 2)] if pair[1] else [])
    events.clear()
    answers = run(split, format_value, tuple(range(2048)))
    assert answers == (False, None) * 1024
    assert events == seen + [("prepare", i) for i in range(2, 2048)]


def errors():
    for exc in (StopIteration, KeyError, ValueError):
        for stage in ("prepare", "finish"):
            for rows, bad in (((0,), 0), ((0, 1), 1), (tuple(range(5)), 3), ((0,) * 40, 0),
                              ((0, 1, 0, 2, 3) * 10, 2), (tuple(range(100)), 7),
                              (tuple(range(500)), 415), (tuple(range(4101)), 4097)):
                for boxed in (False, True):
                    trace = []
                    problem = exc("callback failed")

                    def prepare(x):
                        trace.append(("prepare", x))
                        if x == bad and stage == "prepare":
                            raise problem
                        return (x,) if boxed else x

                    def finish(value):
                        x = value[0] if boxed else value
                        trace.append(("finish", x))
                        if x == bad and stage == "finish":
                            raise problem
                        return x

                    try:
                        run(prepare, finish, rows)
                    except Exception as error:
                        if exc is StopIteration:
                            assert type(error) is RuntimeError
                        else:
                            assert error is problem
                    else:
                        raise AssertionError("failure suppressed")
                    expected = [(s, i) for i in range(bad) for s in ("prepare", "finish")]
                    expected.append(("prepare", bad))
                    if stage == "finish":
                        expected.append(("finish", bad))
                    assert trace == expected


if __name__ == "__main__":
    examples()
    collisions_and_boundaries()
    mixed()
    order_and_reuse()
    errors()
    print("Two-stage checks passed")
