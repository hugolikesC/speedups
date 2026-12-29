"""Check values, type isolation, first-use sharing and callback order."""

from sys import hash_info

import candidate


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    actual = candidate.run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want


def paint():
    def pigment(record):
        return record.partition("|")[2]

    def display(code):
        return code.replace("_", " ").title()

    tiny = ("print-7|sky_blue", "print-9|umber", "print-21|sky_blue")
    assert candidate.run(pigment, display, tiny) == ("Sky Blue", "Umber", "Sky Blue")
    compare(pigment, display, ())
    compare(pigment, display, tiny[:1])

    names = ("sky_blue", "umber", "warm_grey")
    prints = tuple(f"print-{i}|{names[i % 3]}" for i in range(7200))
    calls = []

    def counted(code):
        calls.append(code)
        return display(code)

    assert candidate.run(pigment, counted, prints) == ("Sky Blue", "Umber", "Warm Grey") * 2400
    assert tuple(calls) == names
    compare(pigment, str.upper, prints)
    compare(pigment, str.lower, prints)


def forbidden(*args):
    raise AssertionError("ineligible object was inspected")


class UnfriendlyMeta(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Token(metaclass=UnfriendlyMeta):
    __hash__ = __eq__ = __ne__ = __repr__ = __str__ = __bool__ = forbidden


class Number(int):
    __hash__ = __eq__ = __ne__ = __int__ = forbidden


class Text(str):
    __hash__ = __eq__ = __ne__ = __str__ = forbidden


class Blob(bytes):
    __hash__ = __eq__ = __ne__ = __bytes__ = forbidden


class Unhashable:
    __hash__ = None
    __eq__ = __ne__ = __bool__ = forbidden


def mixed():
    values = (1, True, 1.0, "ink", b"ink", Number(1), Text("ink"), Blob(b"ink"),
              Token(), Unhashable(), (Token(),), False, 0, None)
    expected = (False, "bool", "float", "text", b"bytes", "number subclass",
                "text subclass", "bytes subclass", "token", "unhashable",
                "tuple", "bool", None, "none")
    other_calls = []

    def finish(value):
        t = type(value)
        if t is int:
            return False if value else None
        if t is str:
            return "text"
        if t is bytes:
            return b"bytes"
        other_calls.append(1)
        for kind, name in ((bool, "bool"), (float, "float"), (Number, "number subclass"),
                           (Text, "text subclass"), (Blob, "bytes subclass"),
                           (Token, "token"), (Unhashable, "unhashable"),
                           (tuple, "tuple"), (type(None), "none")):
            if t is kind:
                return name
        raise AssertionError("unexpected value")

    got = candidate.run(lambda v: v, finish, values * 100)
    assert type(got) is tuple and len(got) == 100 * len(values)
    assert len(other_calls) == (len(values) - 4) * 100
    for actual, want in zip(got, expected * 100):
        assert type(actual) is type(want) and actual == want

    # A hostile input can lead to a shareable key and an opaque result.
    result = candidate.run(lambda value: 0, lambda key: Token(), (Token(),) * 512)
    assert len(result) == 512 and all(type(v) is Token for v in result)
    result = candidate.run(lambda value: b"x", lambda key: Unhashable(), (1,) * 512)
    assert len(result) == 512 and all(type(v) is Unhashable for v in result)


def ordering(size, fail_at, stage, error):
    events = []

    def prepare(i):
        events.append(("prepare", i))
        if stage == "prepare" and i == fail_at:
            raise error
        return i

    def finish(i):
        events.append(("finish", i))
        if stage == "finish" and i == fail_at:
            raise error
        return i + 100

    try:
        candidate.run(prepare, finish, tuple(range(size)))
    except Exception as caught:
        if type(error) is StopIteration:
            assert type(caught) is RuntimeError
        else:
            assert caught is error
    else:
        raise AssertionError("lost callback error")
    expected = [(s, i) for i in range(fail_at) for s in ("prepare", "finish")]
    expected.append(("prepare", fail_at))
    if stage == "finish":
        expected.append(("finish", fail_at))
    assert events == expected


def after_hits():
    events = []

    def prepare(i):
        events.append(("prepare", i))
        return i % 2 if i < 100 else 2

    def finish(value):
        events.append(("finish", value))
        if value == 2:
            raise KeyError("unknown pigment")
        return None

    try:
        candidate.run(prepare, finish, tuple(range(130)))
    except KeyError as exc:
        assert exc.args == ("unknown pigment",)
    else:
        raise AssertionError("lost error after cached hits")
    expected = [("prepare", 0), ("finish", 0), ("prepare", 1), ("finish", 1)]
    expected.extend(("prepare", i) for i in range(2, 101))
    assert events == expected + [("finish", 2)]


def main():
    paint()
    mixed()
    after_hits()
    large = tuple(range(15000))
    compare(lambda i: 17 * i - 1, str, large)
    compare(lambda i: i // 2, lambda v: -v, large)
    compare(lambda i: (i % 9 - 4) * hash_info.modulus, str, large[:600])
    compare(lambda i: str(i) if i < 1000 else "same", str.upper, large)
    compare(lambda i: b"same" if i < 1000 else str(i).encode("ascii"), bytes.upper, large)
    for size, index in ((1, 0), (4, 2), (16, 15), (64, 12), (400, 71),
                        (440, 169), (1200, 1199)):
        for where in ("prepare", "finish"):
            for kind in (StopIteration, KeyError, ValueError):
                ordering(size, index, where, kind("check"))


if __name__ == "__main__":
    main()
