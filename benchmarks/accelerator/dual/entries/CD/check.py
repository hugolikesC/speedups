"""Value, order and exception checks for the two-stage batch loop."""

from candidate import run


def compare(a, b):
    assert type(a) is type(b)
    if type(a) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            compare(x, y)
    else:
        assert a == b


def check(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    compare(run(prepare, finish, items), expected)


def cartons(x):
    return (x + 11) // 12


def label(n):
    return "one carton" if n == 1 else f"{n} cartons"


def ordinary():
    assert run(cartons, label, ()) == ()
    assert run(cartons, label, (13,)) == ("2 cartons",)
    assert run(cartons, label, (2, 12, 13, 25, 13)) == (
        "one carton", "one carton", "2 cartons", "3 cartons", "2 cartons")
    check(cartons, label, tuple(range(1, 9301)))
    check(lambda x: x * 11, lambda y: y + 5, tuple(range(12003)))
    check(lambda x: x % 9, lambda y: y * y, (17, 26, 9, 30) * 2800)
    check(lambda x: x - 7, lambda y: y, tuple(range(512)) + (37, 41) * 256)
    check(lambda x: x, lambda y: y + 1, (9,) * 64 + tuple(range(9000)))
    check(lambda x: x, lambda y: (y, None), (0, 0) + tuple(range(1, 8193)))
    check(lambda x: x, lambda y: -y, (-1, -2, 2**320, 0, 2**61 - 1) * 130)
    check(lambda x: -1 - x % 2, lambda y: y * 3, tuple(range(513)))


def shared():
    calls = []
    labels = (False, None, 0, b"", "", True, 1)

    def finish(n):
        calls.append(n)
        return labels[n]

    items = tuple(range(1024))
    compare(run(lambda x: x % 7, finish, items), tuple(labels[x % 7] for x in items))
    assert calls[:7] == list(range(7)) and len(calls) < len(items)
    # A different job receives no entries from the earlier job.
    compare(run(lambda x: x % 7, lambda x: x, items), tuple(x % 7 for x in items))
    calls.clear()

    def prepare(s):
        calls.append(s)
        return len(s)

    words = (b"x", b"yy", b"zz", b"aa") * 400
    compare(run(prepare, lambda x: x + 3, words), (4, 5, 5, 5) * 400)
    assert calls[:4] == list(words[:4]) and len(calls) < len(words)


def forbidden(*args, **kwargs):
    raise AssertionError("unexpected operation on an ineligible value")


class Meta(type):
    __eq__ = __ne__ = __hash__ = __bool__ = __repr__ = forbidden


class Opaque(metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = forbidden
    __repr__ = __str__ = __int__ = __bytes__ = forbidden


class Unhashable(Opaque):
    __hash__ = None


class Number(int, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = forbidden


class Text(str, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = forbidden


class Data(bytes, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = forbidden


def describe(x):
    kind = type(x)
    if kind is int:
        return "integer", x
    if kind is bytes:
        return "bytes", x
    if kind is str:
        return "text", x
    if kind is bool:
        return "boolean"
    if kind is float:
        return "float"
    if kind is Number:
        return "number subclass"
    if kind is Text:
        return "text subclass"
    if kind is Data:
        return "bytes subclass"
    if kind is Opaque:
        return "opaque"
    return "other"


def hostile():
    bad = Opaque()
    unhashable = Unhashable()
    mixed = (b"tile", "tile", 1, True, 1.0, Number(1), Text("tile"), Data(b"tile"),
             bad, unhashable, (unhashable,), None, False, 0)
    for key in (b"tile", "tile", 1):
        data = (key,) * 20 + mixed * 33
        check(lambda x: x, describe, data)
        check(lambda i: data[i], describe, tuple(range(len(data))))
    check(lambda x: x, describe, mixed * 33)
    check(lambda x: b"tile" if type(x) is int else x, describe,
          (1, 1, 2, 2) * 8 + mixed * 33)
    check(lambda x: x, describe, (bad,) * 4100)
    out = run(lambda x: x % 2, lambda y: bad, tuple(range(300)))
    assert len(out) == 300 and all(type(y) is Opaque for y in out)
    events = []

    def prepare(x):
        events.append("prepare")
        return unhashable

    def finish(y):
        events.append("finish")
        return None

    for n in (63, 64, 65, 255, 256, 257, 4095, 4096, 4097):
        events.clear()
        assert run(prepare, finish, (bad,) * n) == (None,) * n
        assert events == ["prepare", "finish"] * n


def failure(n, pos, cycle, groups, error, stage):
    # The negative marker is new in both stages. The next item must not run.
    xs = [i % cycle if cycle else i for i in range(n)]
    xs[pos:pos + 2] = [-1, -2]
    calls = []

    def prepare(x):
        calls.append(("prepare", x))
        if x == -1 and stage == "prepare":
            raise error("marker")
        if x == -2:
            raise AssertionError("advanced past failure")
        return x % groups if groups and x >= 0 else x

    def finish(y):
        calls.append(("finish", y))
        if y == -1:
            raise error("marker")
        return y

    try:
        run(prepare, finish, tuple(xs))
    except Exception as exc:
        assert type(exc) is (RuntimeError if error is StopIteration else error)
        if error is not StopIteration:
            assert exc.args == ("marker",)
    else:
        raise AssertionError("failure was swallowed")
    assert calls[-1] == (stage, -1)
    if stage == "finish":
        assert calls[-2] == ("prepare", -1)


def errors():
    for scenario in ((3, 1, 0, 0), (90, 1, 0, 0), (90, 77, 0, 0),
                     (900, 90, 0, 0), (900, 451, 0, 0), (900, 890, 0, 0),
                     (900, 800, 3, 0), (900, 800, 0, 3), (900, 800, 6, 2),
                     (600, 299, 0, 0), (4097, 4095, 0, 0), (4100, 4097, 0, 0)):
        for stage in ("prepare", "finish"):
            for error in (KeyError, StopIteration, ValueError):
                failure(*scenario, error, stage)


if __name__ == "__main__":
    ordinary()
    shared()
    hostile()
    errors()
