"""Independent checks of results, type boundaries and callback order."""

import candidate


def identity(value):
    return value


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    actual = candidate.run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want)
        if type(want) is float:
            assert got.hex() == want.hex()
        else:
            assert got == want


def hand():
    # The low two digits are bin numbers. Several bins use one aisle sign.
    bins = (1401, 1402, 909, 1416, 998)
    signs = ("Aisle 14", "Aisle 14", "Aisle 09", "Aisle 14", "Aisle 09")
    visits = []

    def sign(aisle):
        visits.append(aisle)
        return f"Aisle {aisle:02d}"

    for _ in range(2):
        assert candidate.run(lambda x: x // 100, sign, bins) == signs
    assert visits == [14, 9, 14, 9]
    assert candidate.run(forbidden, forbidden, ()) == ()
    compare(identity, sign, (3,))


def forbidden(*args):
    raise AssertionError("unexpected value inspection")


class HostileMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=HostileMeta):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __bool__ = __repr__ = __str__ = __getattribute__ = forbidden


class Integer(int, metaclass=HostileMeta):
    __eq__ = __ne__ = __hash__ = __int__ = forbidden


class Text(str, metaclass=HostileMeta):
    __eq__ = __ne__ = __hash__ = __str__ = forbidden


class Binary(bytes, metaclass=HostileMeta):
    __eq__ = __ne__ = __hash__ = __bytes__ = forbidden


def opaque():
    token = Opaque()
    objects = (token, Integer(1), Text("x"), Binary(b"x"), True, None, 1.0, (token,)) * 3
    prepared, finished = [], []

    def prepare(x):
        prepared.append(x)
        return x

    def finish(x):
        finished.append(x)
        return x

    answer = candidate.run(prepare, finish, objects)
    for sequence in (prepared, finished, answer):
        assert len(sequence) == len(objects)
        assert all(left is right for left, right in zip(sequence, objects))

    # The final value can be opaque even when the intermediate is reusable.
    result = candidate.run(lambda x: "shared", lambda x: token, objects)
    assert type(result) is tuple and all(x is token for x in result)
    assert len(result) == len(objects)


def boundaries():
    values = (1, True, 1.0, "1", b"1", 0, False, -0.0, 0.0, None) * 8
    compare(identity, identity, values)
    compare(identity, lambda x: False if x == 2 else None, (2, 1, 2, 1))
    assert hash(-1) == hash(-2)
    compare(identity, lambda x: x + 1, (-2, -1, 2**170, -2**170) * 9)
    # Fill all slots, hit across types, then miss outside the largest table.
    full = tuple(range(4094)) + ("0", b"0")
    compare(identity, identity, full)
    compare(identity, identity, full + (0, b"0", "0", "new", "0", b"0", 4093, 4093))
    mixed = tuple(y for x in range(2600) for y in (x, str(x), str(x).encode("ascii")))
    compare(identity, identity, mixed + mixed[::-1])


def dispatch():
    finished = []

    def trace(value):
        finished.append(value)
        return value

    # Identical spellings can have the same hash in the two string types.
    group = (17, "17", b"17")
    items = group * 12
    assert candidate.run(identity, trace, items) == items
    assert tuple(finished) == group

    # A hit at capacity must not evict an entry. A new text key then
    # releases the integer group, retaining both smaller groups.
    finished.clear()
    full = tuple(range(4094)) + ("a", b"a")
    items = full + (b"a", 0, "a", "b", "a", b"a", 4093, 4093)
    assert candidate.run(identity, trace, items) == items
    assert tuple(finished) == full + ("b", 4093)

    # Hits straddle the earliest possible fill. The real fill comes later.
    finished.clear()
    items = (0,) * 5000 + tuple(range(1, 4096)) + (0, 4096, 0, 0)
    assert candidate.run(identity, trace, items) == items
    assert tuple(finished) == tuple(range(4097)) + (0,)


def batches():
    items = tuple(range(10000))
    compare(identity, lambda x: 5 - x, items)
    compare(identity, lambda x: 5 - x, (9,) * len(items))
    compare(lambda x: x % 53, lambda x: x * 7, items)
    compare(lambda x: str(x % 47), lambda x: x.zfill(5), items)
    compare(lambda x: str(x % 59).encode("ascii"), lambda x: b"bin-" + x, items)
    compare(lambda x: x if x < 5000 else x % 53, identity, items)


def errors():
    for stage in ("prepare", "finish"):
        for error in (KeyError("missing"), ValueError("invalid"), StopIteration("stop")):
            for items in ((3,), (1, 1, 3, 4)):
                events = []

                def prepare(x):
                    events.append(("prepare", x))
                    if x == 3 and stage == "prepare":
                        raise error
                    return x

                def finish(x):
                    events.append(("finish", x))
                    if x == 3:
                        raise error
                    return 2 * x

                try:
                    candidate.run(prepare, finish, items)
                except Exception as caught:
                    if type(error) is StopIteration:
                        assert type(caught) is RuntimeError and caught.__cause__ is error
                    else:
                        assert caught is error
                else:
                    raise AssertionError("callback error was lost")
                prefix = [] if len(items) == 1 else [("prepare", 1), ("finish", 1), ("prepare", 1)]
                prefix.append(("prepare", 3))
                if stage == "finish":
                    prefix.append(("finish", 3))
                assert events == prefix


if __name__ == "__main__":
    hand()
    opaque()
    boundaries()
    dispatch()
    batches()
    errors()
