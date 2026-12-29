"""Ordered, deterministic checks for the two-stage calculation."""
from candidate import run


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert actual == expected


def hand():
    def area(row):
        return row.partition(b"/")[0]

    def heading(key):
        return key.upper() + b" aisle"

    rows = (b"east/05", b"east/07", b"west/02", b"east/11")
    expected = (b"EAST aisle", b"EAST aisle", b"WEST aisle", b"EAST aisle")
    exact(run(area, heading, ()), ())
    exact(run(area, heading, rows[:1]), expected[:1])
    exact(run(area, heading, rows), expected)


def order():
    keys = (3, 3, 5, 3, 8, 5, 3)
    trace = []

    def prepare(i):
        trace.append(("p", i))
        return keys[i]

    def finish(x):
        trace.append(("f", x))
        return {3: None, 5: False, 8: 0}[x]

    for _ in range(2):
        trace.clear()
        exact(run(prepare, finish, tuple(range(len(keys)))),
              (None, None, False, None, 0, False, None))
        assert trace == [("p", 0), ("f", 3), ("p", 1), ("p", 2), ("f", 5),
                         ("p", 3), ("p", 4), ("f", 8), ("p", 5), ("p", 6)]


def forbidden(*args):
    raise AssertionError("Inspected an unsupported object")


class DifficultType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=DifficultType):
    __slots__ = ()
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = __bool__ = forbidden
    __getattribute__ = __repr__ = __str__ = __int__ = __bytes__ = forbidden


class Unhashable:
    __slots__ = ()
    __hash__ = None
    __eq__ = __bool__ = forbidden


class Integer(int, metaclass=DifficultType):
    __hash__ = __eq__ = __ne__ = forbidden


class Text(str):
    __hash__ = __eq__ = __ne__ = forbidden


class Data(bytes):
    __hash__ = __eq__ = __ne__ = forbidden


def identity(x):
    return x


def label(x):
    t = type(x)
    if t is int:
        return x + 7
    if t is str:
        return "s" + x
    if t is bytes:
        return b"b" + x
    return None


def mixed():
    foreign = (True, False, 1.0, -0.0, None, Opaque(), Unhashable(),
               Integer(1), Text("a"), Data(b"a"))
    raw = (1, "a", b"a", -2, -1, 0) + foreign + (1, b"a", "a", -1, -2)
    raw *= 12
    outside = []

    def observe(x):
        result = label(x)
        if result is None:
            outside.append(1)
        return result

    assert hash(-1) == hash(-2)
    exact(run(identity, observe, raw), tuple(map(label, raw)))
    assert len(outside) == 12 * len(foreign)
    exact(run(lambda x: 7, label, foreign), (14,) * len(foreign))
    result = run(identity, lambda x: Opaque(), (1, 1, 2, 1, b"a", "a"))
    assert len(result) == 6 and all(type(x) is Opaque for x in result)


def banks(i):
    x, position = divmod(i, 6)
    return (x, str(x), str(x).encode("ascii"))[position % 3]


def streams():
    items = tuple(range(12000))
    for prepare in (identity, banks, lambda i: i % 11, lambda i: i // 3,
                    lambda i: i if i < 5400 else i % 5,
                    lambda i: i % 7 if i < 4200 else i,
                    lambda i: (i % 13 - 7) << 270):
        expected = tuple(label(prepare(i)) for i in items)
        exact(run(prepare, label, items), expected)
    called = []

    def observe(x):
        called.append(x)
        return str(x)

    exact(run(lambda i: i % 3, observe, items), tuple(str(i % 3) for i in items))
    assert called == [0, 1, 2]
    # Start a constant tail just before, during and after direct intervals.
    for prefix in (0, 15, 16, 47, 48, 239, 495, 496, 751, 5000):
        called.clear()
        rows = tuple(range(prefix + 600))
        actual = run(lambda i: i if i < prefix else -1, observe, rows)
        exact(actual, tuple(map(str, range(prefix))) + ("-1",) * 600)
        assert 1 <= called.count(-1) <= 257


def error(stage, target, exc, n):
    trace = []

    def prepare(i):
        trace.append(("p", i))
        if stage == "p" and i == target:
            raise exc
        return i

    def finish(i):
        trace.append(("f", i))
        if stage == "f" and i == target:
            raise exc
        return i

    try:
        run(prepare, finish, tuple(range(n)))
    except Exception as caught:
        if isinstance(exc, StopIteration):
            assert type(caught) is RuntimeError and caught.__cause__ is exc
        else:
            assert caught is exc
    else:
        raise AssertionError("Lost a callback error")
    expected = [(s, i) for i in range(target) for s in ("p", "f")]
    expected.append(("p", target))
    if stage == "f":
        expected.append(("f", target))
    assert trace == expected


def main():
    hand()
    order()
    mixed()
    streams()
    for stage in ("p", "f"):
        for target, n in ((0, 1), (1, 2), (0, 40), (1, 40), (20, 40),
                          (35, 40), (511, 600)):
            for problem in (StopIteration, KeyError, ValueError):
                error(stage, target, problem("stop"), n)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for this check")
    main()
