"""Independent checks for exact values, callback order and type isolation."""

from sys import hash_info

import candidate


def same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for left, right in zip(actual, expected):
        assert type(left) is type(right)
        assert left == right


def check(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    same(candidate.run(prepare, finish, items), expected)


def pages():
    def page(row):
        return 1 + row // 25

    def label(number):
        return "Page " + str(number)

    rows = (0, 24, 25, 29, 75)
    expected = ("Page 1", "Page 1", "Page 2", "Page 2", "Page 4")
    same(candidate.run(page, label, rows), expected)
    same(candidate.run(page, label, ()), ())
    same(candidate.run(page, label, (24,)), ("Page 1",))
    same(candidate.run(page, label, rows * 200), expected * 200)


def traffic():
    # A unique input stream with recurring indices in a second stage.
    first, last = [], []

    def prepare(x):
        first.append(x)
        return x // 4

    def finish(x):
        last.append(x)
        return (None, False, 0, "", b"")[x % 5]

    items = tuple(range(20_000))
    expected = tuple((None, False, 0, "", b"")[(x // 4) % 5] for x in items)
    same(candidate.run(prepare, finish, items), expected)
    assert tuple(first) == items and len(last) < len(first)
    assert set(last) == set(range(5000))
    repeated = tuple(x // 4 for x in items)
    expected = tuple((None, False, 0, "", b"")[(x // 4) % 5] for x in repeated)
    for _ in range(2):
        first.clear()
        last.clear()
        same(candidate.run(prepare, finish, repeated), expected)
        assert 0 < len(first) < len(repeated) and last
        assert tuple(dict.fromkeys(first)) == tuple(range(5000))

    for n in (31, 32, 33, 127, 128, 159, 160, 161, 415, 416, 417, 928):
        check(lambda x: x % 11, lambda y: 7 - y, tuple(range(n)))

    unique = tuple(range(9000))
    many = (3, 4, 7, 4, 3) * 860
    check(lambda x: x + 1, lambda y: -y, unique)
    for stream in (unique + many, many + unique, unique + many + unique):
        check(lambda x: x % 29, lambda y: y * 2, stream)
    modulus = hash_info.modulus
    colliding = (-1, -2, 0, modulus, -modulus, 1 << 180, 9 * modulus) * 80
    check(lambda x: x, lambda y: y + 7, colliding)
    check(lambda x: colliding[x % 7], lambda y: y * 5, unique)


def forbidden(*args, **kwargs):
    raise AssertionError("unexpected operation on an opaque object")


class HostileType(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Opaque(metaclass=HostileType):
    __getattribute__ = __hash__ = __eq__ = __ne__ = forbidden
    __repr__ = __bool__ = __str__ = __int__ = __len__ = forbidden


class Unhashable:
    __hash__ = None
    __eq__ = __ne__ = __repr__ = __bool__ = forbidden


class Number(int):
    __hash__ = __eq__ = __ne__ = __bool__ = __int__ = forbidden


class Text(str):
    __hash__ = __eq__ = __ne__ = __bool__ = __str__ = forbidden


class Binary(bytes):
    __hash__ = __eq__ = __ne__ = __bool__ = __bytes__ = forbidden


class PassThrough(Opaque):
    def __call__(self, x):
        return x


def mixed():
    unknown = (Number(1), Text("A"), Binary(b"A"), Opaque(), Unhashable(),
               True, 1.0, 1 + 0j, (Unhashable(),), None)
    pool = (1, "A", b"A", 0, False, b"", "", -1, -2) + unknown
    kinds = (int, str, bytes, bool, float, complex, Number, Text, Binary,
             Opaque, Unhashable, tuple, type(None))

    def tag(x):
        for i, kind in enumerate(kinds):
            if type(x) is kind:
                return i
        raise AssertionError("unknown type")

    check(PassThrough(), tag, pool * 100)
    check(lambda x: pool[x % len(pool)], tag, tuple(range(3000)))
    check(PassThrough(), tag, (b"A", "A") * 600 + unknown)
    check(PassThrough(), tag, (1,) * 500 + unknown + (1,) * 10)
    opaque = Opaque()
    result = candidate.run(PassThrough(), lambda x: opaque, pool * 20)
    assert len(result) == 20 * len(pool) and all(type(x) is Opaque for x in result)

    events = []

    def identity(x):
        events.append(tag(x))
        return x

    actual = candidate.run(identity, identity, unknown * 40)
    assert tuple(map(tag, actual)) == tuple(map(tag, unknown * 40))
    assert events == [tag(x) for x in unknown * 40 for _ in range(2)]


def errors():
    streams = (
        ((), False), (tuple(range(8)), False), (tuple(range(55)), False),
        (tuple(range(128)), False), (tuple(range(1300)), False),
        ((2, 3) * 55, False), ((2, 3) * 55, True), (tuple(range(55)), True),
    )
    for prefix, collapse in streams:
        for stage in (0, 1):
            for error in (StopIteration(), KeyError("missing"), ValueError("bad")):
                trace = []

                def step(phase, key):
                    trace.append((phase, key))
                    if key == -9 and phase == stage:
                        raise error
                    return key

                def prepare(key):
                    step(0, key)
                    return 0 if collapse and key >= 0 else key

                try:
                    suffix = (-10, -11) * (16 if len(prefix) == 128 else 1)
                    candidate.run(prepare, lambda y: step(1, y), prefix + (-9,) + suffix)
                except Exception as caught:
                    if type(error) is StopIteration:
                        assert type(caught) is RuntimeError
                    else:
                        assert caught is error
                else:
                    raise AssertionError("lost callback error")
                assert trace[-1] == (stage, -9)
                if stage:
                    assert trace[-2] == (0, -9)
                if not collapse and len(set(prefix)) == len(prefix):
                    assert trace[:2 * len(prefix)] == [
                        (s, x) for x in prefix for s in (0, 1)
                    ]


if __name__ == "__main__":
    pages()
    traffic()
    mixed()
    errors()
