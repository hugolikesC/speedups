"""Order, exact-type and differential checks for a first-use two-stage map."""

from candidate import run


def identity(x):
    return x


def check(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    got = run(prepare, finish, items)
    assert type(got) is tuple and len(got) == len(expected)
    for a, b in zip(got, expected):
        assert type(a) is type(b)
        assert a == b


def examples():
    # The last field gives a tile count. One tray holds six tiles.
    labels = ("lime/14", "clay/6", "ink/14", "sky/0", "lime/14")
    counts = lambda s: int(s.partition("/")[2])
    trays = lambda n: (n + 5) // 6
    assert run(counts, trays, labels * 47) == (3, 1, 3, 0, 3) * 47
    assert run(counts, trays, ()) == ()
    assert run(counts, trays, ("sand/7",)) == (2,)

    # Confirm both levels actually reuse results, including None and False.
    prepared = []
    finished = []

    def group(x):
        prepared.append(x)
        return x % 2

    def flag(x):
        finished.append(x)
        return False if x else None

    def verify(values):
        result = run(group, flag, values)
        assert type(result) is tuple and len(result) == len(values)
        for x, v in zip(values, result):
            assert v is (False if x % 2 else None)

    unique = tuple(range(3137))
    verify(unique)
    assert tuple(prepared) == unique and tuple(finished) == (0, 1)
    prepared.clear()
    finished.clear()
    verify((0, 1) * 1161)
    assert tuple(prepared) == (0, 1) and tuple(finished) == (0, 1)
    check(lambda x: -x, lambda x: x - 9, (0, 1) * 1161)


def traffic():
    distinct = tuple(range(12349))
    check(lambda x: x + 2**130, lambda y: 7 - y, distinct)
    check(lambda x: x // 2, lambda y: str(y).encode("ascii"), distinct)
    pairs = tuple(x // 2 for x in range(20537))
    check(lambda x: x // 2, lambda y: y * y, pairs)
    check(identity, lambda y: 4 * y, pairs)
    check(identity, lambda x: x + 1, (-1, -2, 2**130, 0) * 1040)
    check(lambda x: (-1, -2)[x % 2], lambda x: x * 17, distinct)
    check(lambda x: str(x % 3), len, distinct)
    check(lambda x: x[1:], len, (b"one", b"two", b"three") * 713)
    changing = tuple(range(2200)) + (7, 9, 11) * 752 + tuple(range(2900, 5800))
    check(lambda x: 3 * x, lambda x: x - 1, changing + changing[::-1])
    check(lambda x: x if x < 3300 else x % 5, lambda y: y + 1, distinct)
    check(lambda x: x % 13 if x < 2300 else x, lambda y: y - 1, distinct)
    for n in (0, 1, 15, 16, 23, 24, 25, 47, 48, 49, 143, 144, 145, 4096, 4097):
        check(lambda x: x % 5, lambda y: y * 2, tuple(range(n)))


def forbidden(*args, **kwargs):
    raise AssertionError("an ineligible value was inspected")


class TrickyMeta(type):
    __hash__ = __eq__ = __ne__ = __bool__ = forbidden


class Opaque(metaclass=TrickyMeta):
    __slots__ = ()
    __hash__ = __eq__ = __ne__ = __bool__ = __str__ = __repr__ = forbidden


class Unhashable:
    __slots__ = ()
    __hash__ = None
    __eq__ = __bool__ = forbidden


class Number(int):
    __hash__ = __eq__ = __bool__ = __int__ = forbidden


class Text(str):
    __hash__ = __eq__ = __bool__ = __str__ = forbidden


class Blob(bytes):
    __hash__ = __eq__ = __bool__ = __bytes__ = forbidden


def classify(x):
    t = type(x)
    if t is int:
        return 1
    if t is bool:
        return 2
    if t is float:
        return 3
    if t is str:
        return 4
    if t is bytes:
        return 5
    if t is Opaque:
        return 6
    return 7


def mixed():
    values = (1, True, 1.0, "x", b"x", Number(1), Text("x"), Blob(b"x"),
              Opaque(), Unhashable(), None, (Unhashable(),))
    for first in (1, b"x", "x", Opaque(), True):
        data = (first,) * 16 + values * 129
        check(identity, classify, data)
        check(classify, lambda x: x * x, data)
        check(data.__getitem__, classify, tuple(range(len(data))))
    # A type switch must empty the old table before the new keys can enter.
    switch = ("label",) + (b"label",) * 1400 + ("label",) * 1400
    check(identity, classify, switch)
    check(switch.__getitem__, classify, tuple(range(len(switch))))
    check(identity, classify, (Opaque(), Unhashable()) * 100)
    calls = []

    def observe(x):
        calls.append(type(x))
        return x

    unsupported = (False, 0.0, Opaque(), Unhashable(), Number(7), Text("x")) * 100
    run(observe, observe, unsupported)
    assert len(calls) == 2 * len(unsupported)
    result = run(lambda x: Opaque(), identity, (7, 7, 9) * 120)
    assert len(result) == 360 and all(type(x) is Opaque for x in result)
    result = run(lambda x: x % 3, lambda x: Unhashable(), tuple(range(600)))
    assert len(result) == 600 and all(type(x) is Unhashable for x in result)


def errors():
    # Fail during a tiny direct run, discovery, a skipped gap, and each hot loop.
    cases = (((0, 1), identity), (tuple(range(9)), identity),
             (tuple(range(39)), identity), ((3, 4) * 19, identity),
             (tuple(range(45)), lambda x: x % 3),
             ((0, 1, 2, 1) * 12, lambda x: x % 2))
    for prefix, transform in cases:
        for stage in ("prepare", "finish"):
            for error in (KeyError, ValueError, StopIteration):
                events = []
                failure = error("from callback")

                def prepare(x):
                    events.append(("prepare", x))
                    if x == -1:
                        if stage == "prepare":
                            raise failure
                        return -1
                    return transform(x)

                def finish(y):
                    events.append(("finish", y))
                    if y == -1:
                        raise failure
                    return y

                tail = (999,) * (1 if len(prefix) < 4 else 200)
                try:
                    run(prepare, finish, prefix + (-1,) + tail)
                except Exception as exc:
                    if error is StopIteration:
                        assert type(exc) is RuntimeError
                    else:
                        assert exc is failure
                else:
                    raise AssertionError("callback error disappeared")
                assert events[-1] == (stage, -1)
                assert ("prepare", 999) not in events
                for i, (name, y) in enumerate(events):
                    if name == "finish":
                        previous, x = events[i - 1]
                        assert i > 0 and previous == "prepare"
                        assert y == (-1 if x == -1 else transform(x))
                if transform is identity and len(set(prefix)) == len(prefix):
                    expected = [(name, x) for x in prefix for name in ("prepare", "finish")]
                    expected.append(("prepare", -1))
                    if stage == "finish":
                        expected.append(("finish", -1))
                    assert events == expected


if __name__ == "__main__":
    examples()
    traffic()
    mixed()
    errors()
