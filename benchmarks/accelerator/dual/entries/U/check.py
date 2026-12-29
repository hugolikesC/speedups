"""Small functional and callback-order checks for the two-stage mapper."""

import candidate


def identity(value):
    return value


def check_values(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want)
        assert got == want


def unexpected(*args):
    raise AssertionError("unexpected operation")


class GuardedType(type):
    __eq__ = __ne__ = __hash__ = unexpected


class GuardedInt(int, metaclass=GuardedType):
    __eq__ = __ne__ = __hash__ = __bool__ = __repr__ = unexpected


class GuardedText(str, metaclass=GuardedType):
    __hash__ = __eq__ = __ne__ = __len__ = __repr__ = unexpected


class GuardedBytes(bytes, metaclass=GuardedType):
    __hash__ = __eq__ = __ne__ = __len__ = __repr__ = unexpected


class Opaque(metaclass=GuardedType):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __repr__ = __bool__ = unexpected


def lengths():
    def centimetres(row):
        return int(row.partition(b",")[2])

    def metres(cm):
        return f"{cm // 100}.{cm % 100:02d} m"

    orders = (b"A,175", b"B,300", b"C,175", b"D,8")
    check_values(candidate.run(centimetres, metres, orders),
                 ("1.75 m", "3.00 m", "1.75 m", "0.08 m"))
    check_values(candidate.run(unexpected, unexpected, ()), ())
    check_values(candidate.run(centimetres, metres, (b"E,50",)), ("0.50 m",))


def recurring():
    values = (None, False, 0, True, 1, "", b"")
    rows = tuple((i, i % len(values)) for i in range(5040))
    trace = []

    def prepare(row):
        trace.append(("input", row[0]))
        return row[1]

    def finish(code):
        trace.append(("output", code))
        return values[code]

    check_values(candidate.run(prepare, finish, rows), values * 720)
    expected = []
    for i, code in rows:
        expected.append(("input", i))
        if i < len(values):
            expected.append(("output", code))
    assert trace == expected

    for x in (b"code", "code", 7):
        inputs = (x,) * 300
        check_values(candidate.run(identity, lambda v: v + v, inputs), (x + x,) * 300)
        check_values(candidate.run(identity, identity, inputs), inputs)


def traffic():
    distinct = tuple(range(10301))
    paired = tuple(i // 2 for i in range(12000)) + (0, 1, 5999, 4096)
    assert hash(-1) == hash(-2)
    collisions = (-1, -2, -1, 1 << 220, -(1 << 220), -2) * 500
    for keys in (distinct, paired, collisions, distinct + collisions, collisions + distinct):
        check_values(candidate.run(identity, lambda v: v * 3, keys),
                     tuple(v * 3 for v in keys))


def mixed():
    unsupported = (Opaque(), GuardedInt(0), GuardedText("A"), GuardedBytes(b"A"),
                   True, 1.0, False, None, (Opaque(),))
    # No reuse is permitted for these intermediates. Inspect types only.
    calls = []

    def classify(value):
        calls.append(type(value))
        return type(value) is bool

    keys = unsupported * 75
    check_values(candidate.run(identity, classify, keys), tuple(type(x) is bool for x in keys))
    assert len(calls) == len(keys)
    assert all(t is type(x) for t, x in zip(calls, keys))

    primitive = (1, True, 1.0, b"alpha", "alpha", b"alpha", 0, False, 0.0)
    mixed_keys = (primitive * 30 + unsupported) * 5
    check_values(candidate.run(identity, classify, mixed_keys),
                 tuple(type(x) is bool for x in mixed_keys))
    tags = candidate.run(identity, type, mixed_keys)
    assert len(tags) == len(mixed_keys)
    assert all(tag is type(x) for tag, x in zip(tags, mixed_keys))
    opaque = candidate.run(lambda x: 1, lambda value: Opaque(), keys)
    assert type(opaque) is tuple and len(opaque) == len(keys)
    assert all(type(x) is Opaque for x in opaque)


def fail_at(n, index, stage, error, wrap=False):
    trace = []

    def prepare(i):
        trace.append(("p", i))
        if i == index and stage == "p":
            raise error
        return (i,) if wrap else i

    def finish(value):
        i = value[0] if wrap else value
        trace.append(("f", i))
        if i == index and stage == "f":
            raise error
        return i * 2

    try:
        candidate.run(prepare, finish, tuple(range(n)))
    except Exception as exc:
        if type(error) is StopIteration:
            assert type(exc) is RuntimeError
        else:
            assert exc is error
    else:
        raise AssertionError("missing exception")
    expected = [(part, i) for i in range(index) for part in ("p", "f")]
    expected.append(("p", index))
    if stage == "f":
        expected.append(("f", index))
    assert trace == expected


def main():
    lengths()
    recurring()
    traffic()
    mixed()
    for n, index in ((1, 0), (13, 4), (800, 1), (800, 67), (800, 529), (800, 799)):
        for stage in ("p", "f"):
            for kind in (KeyError, ValueError, StopIteration):
                fail_at(n, index, stage, kind("bad record"))
                fail_at(n, index, stage, kind("bad record"), wrap=True)


if __name__ == "__main__":
    main()
