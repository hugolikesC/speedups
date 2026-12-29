"""Correctness and callback checks for a first-call two-stage map."""

import candidate


def forbidden(*args):
    raise AssertionError("an ineligible object was inspected")


class HostileMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=HostileMeta):
    __slots__ = ()
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden
    __bool__ = __repr__ = __str__ = __bytes__ = forbidden
    __len__ = __iter__ = __getitem__ = __getattribute__ = forbidden


class Unhashable(Opaque):
    __slots__ = ()
    __hash__ = None


class Number(Opaque, int):
    __slots__ = ()


class Text(Opaque, str):
    __slots__ = ()


class Binary(Opaque, bytes):
    __slots__ = ()


def same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want)
        if type(want) is not Opaque:
            assert got == want


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    same(candidate.run(prepare, finish, items), expected)


def hand_cases():
    # A rack holds twelve numbered bins on each shelf.
    def shelf(number):
        return 1 + (number - 1) // 12

    def sign(row):
        return f"Shelf {row}"

    values = (1, 12, 13, 37, 8)
    signs = ("Shelf 1", "Shelf 1", "Shelf 2", "Shelf 4", "Shelf 1")
    same(candidate.run(shelf, sign, ()), ())
    same(candidate.run(shelf, sign, (13,)), ("Shelf 2",))
    same(candidate.run(shelf, sign, values), signs)
    same(candidate.run(shelf, sign, values * 160), signs * 160)
    compare(shelf, sign, tuple(range(1, 12001)))


def reuse_cases():
    ids = tuple(range(12000))
    for make_key in (lambda x: str(x % 31), lambda x: bytes([x % 7]),
                     lambda x: x // 2, lambda x: (x % 127) << 90):
        prepared, finished = [], []

        def prepare(x):
            prepared.append(x)
            return make_key(x)

        def finish(v):
            finished.append(v)
            return v * 3

        actual = candidate.run(prepare, finish, ids)
        assert prepared == list(ids)
        assert len(finished) < len(ids)
        assert tuple(dict.fromkeys(finished)) == tuple(dict.fromkeys(map(make_key, ids)))
        same(actual, tuple(make_key(x) * 3 for x in ids))

    repeated = tuple(i // 2 for i in ids)
    prepared = []

    def double(x):
        prepared.append(x)
        return 2 * x

    same(candidate.run(double, str, repeated), tuple(str(2 * x) for x in repeated))
    assert len(prepared) < len(repeated)
    compare(str, len, ids + repeated + ids)
    compare(str, len, repeated + ids + repeated)
    assert hash(-1) == hash(-2)
    collisions = (-1, -2, (1 << 61) - 1, 0, -(1 << 61) + 1)
    compare(str, str.upper, collisions * 500)
    compare(lambda x: collisions[x % len(collisions)], str, ids)
    compare(lambda x: x + 1, lambda x: x * 2, repeated)
    compare(lambda x: x + 2, lambda x: x * 3, repeated)


def transitions():
    # Distinct records, consecutive groups, long cycles and distinct records again.
    items = tuple(range(18000))
    calls = []

    def group(i):
        if i < 3000:
            return str(i)
        if i < 9000:
            return i // 6
        if i < 15000:
            return bytes([i % 83])
        return str(i)

    def copy(v):
        calls.append(v)
        return v

    same(candidate.run(group, copy, items), tuple(map(group, items)))
    assert sum(type(v) is int for v in calls) < 6000
    assert sum(type(v) is bytes for v in calls) < 6000


def tag(v):
    kind = type(v)
    if kind is str or kind is bytes or kind is int or kind is bool:
        return v
    if kind is Number:
        return "number subclass"
    if kind is Text:
        return "text subclass"
    if kind is Binary:
        return "bytes subclass"
    if kind is float:
        return "float"
    return None


def mixed_cases():
    unsupported = (Opaque(), Unhashable(), Number(1), Text("a"), Binary(b"a"),
                   True, False, 1.0, -0.0, None)
    mixed = ("a", b"a", 1, True, 1.0, 0, False, "x", b"x") + unsupported
    for data in (unsupported * 40, (1,) * 17 + mixed * 100,
                 ("a",) * 16 + mixed * 70, (b"a",) * 18 + mixed * 100):
        compare(lambda x: x, tag, data)
        compare(lambda x: data[x], tag, tuple(range(len(data))))
    for item in unsupported:
        seen = []

        def touch(v):
            seen.append(type(v))
            return v

        result = candidate.run(touch, touch, (item,) * 100)
        assert len(seen) == 200 and all(t is type(item) for t in seen)
        assert len(result) == 100 and all(type(x) is type(item) for x in result)

    opaque = Opaque()
    answers = (None, False, 0, "", b"", opaque)
    compare(lambda x: x % 6, lambda v: answers[v], tuple(range(2000)))
    compare(lambda x: x, lambda v: answers[v], tuple(range(6)) * 500)


def expect_error(prepare, finish, items, problem):
    try:
        candidate.run(prepare, finish, items)
    except Exception as caught:
        if type(problem) is StopIteration:
            assert type(caught) is RuntimeError and caught.__cause__ is problem
        else:
            assert caught is problem
    else:
        raise AssertionError("callback error was lost")


def errors():
    for size, stop in ((1, 0), (100, 7), (100, 42), (3000, 1155)):
        items = tuple(range(size))
        for stage in (0, 1):
            for error in (StopIteration(), KeyError("callback"), ValueError("bad")):
                trace = []

                def tick(which, x):
                    trace.append((which, x))
                    if x == stop and which == stage:
                        raise error
                    return x

                expect_error(lambda x: tick(0, x), lambda v: tick(1, v), items, error)
                assert trace == [(j, i) for i in range(stop) for j in (0, 1)] + [
                    (j, stop) for j in range(stage + 1)]

    for raw_repeat in (True, False):
        items = ((0, 1) * 20 if raw_repeat else tuple(range(40))) + (40, 41)
        for error in (KeyError(40), StopIteration()):
            def prepare(x):
                assert x < 41
                return 40 if x == 40 else x % 2

            def finish(v):
                if v == 40:
                    raise error
                return None

            expect_error(prepare, finish, items, error)


if __name__ == "__main__":
    hand_cases()
    reuse_cases()
    transitions()
    mixed_cases()
    errors()
    print("Ordered two-stage map checks passed.")
