"""Check ordered composition, primitive key selection and error propagation."""

from sys import hash_info

import candidate


def identity(value):
    return value


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    elif type(actual) is float:
        assert actual.hex() == expected.hex()
    else:
        assert actual == expected


def verify(prepare, finish, items):
    reference = tuple(finish(prepare(x)) for x in items)
    exact(candidate.run(prepare, finish, items), reference)


def cartons():
    def prepare(line):
        return (int(line.partition("/")[0]) + 11) // 12

    def finish(amount):
        return "1 carton" if amount == 1 else f"{amount} cartons"

    rows = ("13/blue", "24/red", "12/grey", "13/blue", "0/white")
    labels = ("2 cartons", "2 cartons", "1 carton", "2 cartons", "0 cartons")
    for repeat in (0, 1, 100):
        exact(candidate.run(prepare, finish, rows * repeat), labels * repeat)
    exact(candidate.run(prepare, finish, rows[:1]), ("2 cartons",))


def sharing():
    # Unrelated records have the same intermediate. Observe skipped calls.
    seen = []

    def render(bucket):
        seen.append(bucket)
        return (None, False, 0, b"", "")[bucket]

    records = tuple(range(10000))
    actual = candidate.run(lambda i: i % 5, render, records)
    exact(actual, (None, False, 0, b"", "") * 2000)
    assert seen == [0, 1, 2, 3, 4]

    seen.clear()
    keys = (b"west", b"north", b"east") * 3000

    def parse(code):
        seen.append(code)
        return len(code)

    verify(identity, len, keys)
    exact(candidate.run(parse, str, keys), ("4", "5", "4") * 3000)
    assert seen == [b"west", b"north", b"east"]
    exact(candidate.run(parse, identity, keys), (4, 5, 4) * 3000)
    assert len(seen) == 6

    verify(lambda x: x + (1 << 150), lambda x: (x, -x), records)
    # Both routes see a small vocabulary followed by many new keys.
    burst = (0, 1, 2) * 100 + tuple(range(4000)) + (3, 4) * 150
    verify(lambda x: -x, str, burst)
    verify(burst.__getitem__, lambda x: x * 3, tuple(range(len(burst))))
    colliding = tuple(hash_info.modulus * i for i in range(-8, 9)) + (-1, -2)
    verify(identity, lambda x: x + 5, colliding * 200)
    verify(lambda x: colliding[x % len(colliding)], str, records)


def boundaries():
    for n in (2, 15, 16, 17, 31, 127, 128, 255, 256, 257, 1023, 1024):
        items = tuple(range(n))
        verify(lambda i: bytes((i % 3,)), lambda b: (b, b[0] == 1), items)
        verify(lambda i: str(i % 11), lambda s: s * 2, items)
        verify(lambda i: i // 3, lambda i: (None, 0, False)[i % 3], items)


def interleaving():
    # A complete input hit and a prepared hit occur in the same prefix.
    events = []

    def prepare(value):
        events.append(("read", value))
        return value // 2

    def finish(value):
        events.append(("label", value))
        return -value

    rows = (2, 3, 2, 4, 5, 6, 7, 7) * 2
    exact(candidate.run(prepare, finish, rows), (-1, -1, -1, -2, -2, -3, -3, -3) * 2)
    assert events[:8] == [
        ("read", 2), ("label", 1), ("read", 3), ("read", 4),
        ("label", 2), ("read", 5), ("read", 6), ("label", 3),
    ]


def forbidden(*args, **kwargs):
    raise AssertionError("the runner examined an unsupported object")


class Guard(type):
    __hash__ = __eq__ = forbidden


class Opaque(metaclass=Guard):
    __slots__ = ()
    __hash__ = None
    __eq__ = __lt__ = __bool__ = __str__ = __repr__ = forbidden
    __getattribute__ = __len__ = __int__ = __bytes__ = forbidden


class Number(int, metaclass=Guard):
    __hash__ = __eq__ = __lt__ = __int__ = __bool__ = forbidden


class Word(str):
    __hash__ = __eq__ = __str__ = forbidden


class Blob(bytes):
    __hash__ = __eq__ = __bytes__ = forbidden


def mixed():
    cases = (("x", b"x", 0, False, 1.0, True, -0.0),
             (1, True, 1.0, 0, False, 0.0, -0.0, None),
             (b"d", "d", None, False, 2.5),
             (None, 1.0, True, 1, b"d", "d"))
    for pattern in cases:
        rows = pattern * 400
        verify(identity, identity, rows)
        verify(rows.__getitem__, identity, tuple(range(len(rows))))

    hostile = (Number(1), Word("x"), Blob(b"x"), Opaque(), (Opaque(),))
    for value in hostile:
        calls = []

        def observed(x):
            calls.append(type(x))
            return x

        result = candidate.run(observed, observed, (value,) * 300)
        assert len(calls) == 600 and len(result) == 300
        assert all(type(x) is type(value) for x in result)

    # A foreign value can appear after either index has been selected.
    rows = (1, 2, 3) * 100 + hostile * 3 + (1, 2, 3) * 100
    for result in (candidate.run(identity, identity, rows),
                   candidate.run(rows.__getitem__, identity, tuple(range(len(rows))))):
        assert len(result) == len(rows)
        assert all(type(a) is type(b) for a, b in zip(result, rows))

    # An eligible input may have a result that cannot be examined at all.
    assert all(type(x) is Opaque for x in
               candidate.run(identity, lambda x: Opaque(), (2, 3) * 200))


def errors():
    for mode in ("single", "short", "prefix", "direct", "input", "prepared"):
        target = {"single": 0, "short": 3, "prefix": 1}.get(mode, 500)
        n = {"single": 1, "short": 7}.get(mode, 700)
        rows = tuple(range(n))
        if mode == "input":
            rows = (0, 1) * 250 + rows[500:]
        for stage in ("prepare", "finish"):
            for error in (KeyError, ValueError, StopIteration, StopAsyncIteration):
                events = []

                def prepare(x):
                    events.append(("prepare", x))
                    if stage == "prepare" and x == target:
                        raise error("requested item")
                    return x % 2 if mode == "prepared" and x < target else x

                def finish(y):
                    events.append(("finish", y))
                    if stage == "finish" and y == target:
                        raise error("requested item")
                    return y

                try:
                    candidate.run(prepare, finish, rows)
                except Exception as exc:
                    assert type(exc) is (RuntimeError if error is StopIteration else error)
                    if error is not StopIteration:
                        assert exc.args == ("requested item",)
                else:
                    raise AssertionError("missing error")
                assert events[-1] == (stage, target)
                assert events.count((stage, target)) == 1
                if mode not in ("input", "prepared"):
                    expected = [(s, i) for i in range(target) for s in ("prepare", "finish")]
                    expected.append(("prepare", target))
                    if stage == "finish":
                        expected.append(("finish", target))
                    assert events == expected


if __name__ == "__main__":
    cartons()
    sharing()
    boundaries()
    interleaving()
    mixed()
    errors()
    print("Composition checks passed")
