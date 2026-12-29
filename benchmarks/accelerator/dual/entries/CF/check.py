"""Functional comparisons and checks of observable callback order."""

from candidate import run


def identity(x):
    return x


def check_values(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    result = run(prepare, finish, items)
    assert type(result) is tuple and len(result) == len(items)
    for got, want in zip(result, expected):
        assert type(got) is type(want)
        assert got == want


def labels():
    def quantity(record):
        return int(record.split()[1])

    def sheets(count):
        return (count + 11) // 12

    records = (b"A 25", b"B 12", b"C 25", b"D 0")
    assert run(quantity, sheets, records) == (3, 1, 3, 0)
    assert run(quantity, sheets, ()) == ()
    assert run(quantity, sheets, records[:1]) == (3,)

    # Distinct print jobs with recurring quantities. Check when calls occur.
    jobs = tuple(b"job%d %d" % (i, (25, 12, 25, 0)[i % 4]) for i in range(3072))
    events = []

    def parse(x):
        events.append(("prepare", x))
        return quantity(x)

    def pack(q):
        events.append(("finish", q))
        return sheets(q)

    result = run(parse, pack, jobs)
    assert result == (3, 1, 3, 0) * 768
    expected = []
    seen = set()
    for job in jobs:
        q = quantity(job)
        expected.append(("prepare", job))
        if q not in seen:
            expected.append(("finish", q))
            seen.add(q)
    assert events == expected


def traffic():
    assert hash(-1) == hash(-2)
    collisions = (-1, -2, -(1 << 195), 0, 1 << 219) * 500
    check_values(identity, lambda x: x + 2, collisions)
    check_values(lambda x: collisions[x], identity, tuple(range(len(collisions))))
    for n in (1, 63, 64, 65, 137, 1024, 2047, 2048, 2049, 8193):
        fresh = tuple(range(n))
        check_values(lambda x: x * 17, lambda y: y - 8, fresh)
        check_values(lambda x: str(x % 4), int, fresh)
        check_values(lambda x: bytes([x % 3]), lambda y: y[0], fresh)
    # Long cold prefix, warm start followed by sparse repeats, then table overflow.
    for items in (tuple(range(2048)) + (-1, -2) * 1024,
                  (7, 8) * 64 + tuple(7 if i % 24 == 0 else i for i in range(900)),
                  tuple(i // 2 for i in range(10000))):
        check_values(identity, str, items)
        check_values(lambda i: items[i], str, tuple(range(len(items))))
    repeated = ("red", "blue", "red") * 100
    saved = run(str.upper, len, repeated)
    assert run(str.upper, str.lower, repeated) == repeated
    assert saved == (3, 4, 3) * 100


def forbidden(*args):
    raise AssertionError("unexpected inspection of an opaque value")


class BanComparison(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Hidden(metaclass=BanComparison):
    __hash__ = None
    __eq__ = __ne__ = __repr__ = __str__ = __bool__ = __getattribute__ = forbidden


class SpecialInt(int):
    __hash__ = __eq__ = __ne__ = __int__ = __repr__ = __bool__ = forbidden


class SpecialBytes(bytes):
    __hash__ = __eq__ = __ne__ = __bytes__ = __str__ = __repr__ = forbidden


def mixed():
    token = Hidden()
    group = (b"x", "x", 1, True, 1.0, SpecialBytes(b"x"), SpecialInt(1), token, None)

    def tag(x):
        kind = type(x)
        if kind is bytes:
            return b"plain"
        if kind is str:
            return "plain"
        if kind is int:
            return 0
        if kind is bool:
            return False
        if kind is float:
            return None
        if kind is SpecialBytes:
            return 11
        if kind is SpecialInt:
            return 13
        return (kind is Hidden,)

    for items in (group * 64, (token,) * 100, (SpecialInt(1),) * 96,
                  (b"x",) * 127 + group, (1,) * 127 + group):
        check_values(identity, tag, items)
        check_values(lambda i: items[i], tag, tuple(range(len(items))))
    result = run(lambda x: x % 3, lambda y: token, tuple(range(300)))
    assert len(result) == 300 and all(type(v) is Hidden for v in result)


def errors():
    numbers = tuple(range(4096))
    transition = lambda x: -1 if x < 64 else x
    cases = (
        ((0, 1, 2), identity, 1),
        (numbers, identity, 0),
        (numbers, identity, 900),
        (numbers, identity, 2051),
        (numbers, identity, 4095),
        ((-1,) * 80 + numbers[:512], identity, 1),
        (numbers[:512], transition, 64),
        (numbers[:512], transition, 511),
    )
    for items, transform, bad in cases:
        for stage in (0, 1):
            for exc in (KeyError("absent"), StopIteration("done"), ValueError("bad")):
                events = []

                def before(x):
                    events.append((0, x))
                    if stage == 0 and x == bad:
                        raise exc
                    return transform(x)

                def after(y):
                    events.append((1, y))
                    if stage == 1 and y == bad:
                        raise exc
                    return y

                try:
                    run(before, after, items)
                except Exception as caught:
                    if type(exc) is StopIteration:
                        assert type(caught) is RuntimeError
                    else:
                        assert caught is exc
                else:
                    raise AssertionError("an exception was lost")
                assert events[-1] == (stage, bad)
                if stage == 1:
                    assert events[-2] == (0, bad)


if __name__ == "__main__":
    labels()
    traffic()
    mixed()
    errors()
