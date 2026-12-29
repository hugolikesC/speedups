"""Exercise ordered evaluation, exact types, bounded groups and failures."""

from candidate import run


def verify(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    actual = run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want


def forbidden(*args):
    raise AssertionError("unexpected value operation")


class Guard(type):
    __eq__ = __ne__ = __hash__ = forbidden


class SpecialInt(int, metaclass=Guard):
    __eq__ = __ne__ = __lt__ = __hash__ = __bool__ = forbidden
    __int__ = __str__ = __repr__ = forbidden


class Opaque(metaclass=Guard):
    __slots__ = ("marker",)
    __hash__ = None
    __eq__ = __ne__ = __lt__ = __bool__ = __str__ = __repr__ = forbidden

    def __init__(self, marker):
        self.marker = marker


def tag(item):
    kind = type(item)
    if kind is Opaque:
        return item.marker
    if kind is SpecialInt:
        return None
    if kind is str:
        return "text"
    if kind is bytes:
        return b"text"
    return item


def mixed_cases():
    cases = (1, True, 1.0, "x", b"x", SpecialInt(1), None, Opaque(75),
             False, 0, 0.0, Opaque(-4), b"x", "x")
    verify(lambda x: x, tag, cases * 60)
    verify(lambda i: cases[i % len(cases)], tag, tuple(range(900)))
    verify(lambda x: x, lambda x: 7 * x, (-1, -2, 2**400, -2**400) * 300)
    # Both the input and intermediate are ineligible. Even repeated objects
    # must reach each callback, and the final result can itself be opaque.
    calls = []

    def first(x):
        calls.append(1)
        return x

    def second(x):
        calls.append(2)
        return Opaque(tag(x))

    rows = (Opaque(7), SpecialInt(9), True, 3.5) * 500
    result = run(first, second, rows)
    assert calls == [1, 2] * len(rows)
    assert tuple(x.marker for x in result) == (7, None, True, 3.5) * 500
    result = run(lambda x: x % 5, Opaque, tuple(range(800)))
    assert tuple(x.marker for x in result) == tuple(i % 5 for i in range(800))
    # Equal numeric values with distinct types must survive raw and prepared
    # hits. Change the second callback on the same input in the next call.
    values = (None, False, 0, 0.0)
    for size in (47, 48, 49, 63, 64, 65, 127, 128, 129, 513):
        batch = tuple(range(size))
        verify(lambda i: i % 4, values.__getitem__, batch)
        verify(lambda i: i % 4, str, batch)
        verify(lambda i: i, values.__getitem__, tuple(i % 4 for i in batch))


def traffic():
    numbers = tuple(range(12000))
    verify(lambda i: i * 3, lambda x: x - 7, numbers)
    verify(lambda i: i // 2, lambda x: x * x, numbers)
    verify(lambda i: i, lambda x: -x, tuple(i // 2 for i in numbers))

    # Only a late interval has a recurring intermediate, with a period
    # longer than one probe. Outside the interval all intermediates differ.
    def key(i):
        return -(i % 37) - 1 if 7000 <= i < 10100 else i

    calls = []

    def finish(value):
        calls.append(value)
        return value * 11

    result = run(key, finish, numbers)
    assert result == tuple(key(i) * 11 for i in numbers)
    assert len(calls) < len(numbers)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(map(key, numbers)))
    verify(key, lambda x: x + 5, numbers[::-1])

    orders = (b"7", b"10", b"13", b"22") * 2000
    prepared = []

    def pack(row):
        prepared.append(row)
        return (int(row) + 9) // 10

    assert run(pack, lambda n: 2 + 3 * n, orders) == (5, 5, 8, 11) * 2000
    assert len(prepared) < len(orders)
    verify(int, str, orders)


def failures():
    for size, bad in ((1, 0), (80, 5), (80, 27), (901, 900)):
        for stage in ("prepare", "finish"):
            for error in (KeyError("missing"), ValueError("invalid"), StopIteration()):
                events = []

                def step(name, i):
                    events.append((name, i))
                    if name == stage and i == bad:
                        raise error
                    return i

                try:
                    run(lambda i: step("prepare", i), lambda i: step("finish", i),
                        tuple(range(size)))
                except (KeyError, ValueError, RuntimeError) as exc:
                    if type(error) is StopIteration:
                        assert type(exc) is RuntimeError
                    else:
                        assert exc is error
                else:
                    raise AssertionError("missing callback failure")

                expected = [(s, i) for i in range(bad) for s in ("prepare", "finish")]
                expected.append(("prepare", bad))
                if stage == "finish":
                    expected.append(("finish", bad))
                assert events == expected

    # During sustained reuse, a new intermediate still has to finish before
    # preparing the following position. Its KeyError must escape immediately.
    seen = []

    def prepare(i):
        seen.append(i)
        return 1 if i == 253 else 0

    try:
        run(prepare, {0: False}.__getitem__, tuple(range(500)))
    except KeyError as exc:
        assert exc.args == (1,) and seen == list(range(254))
    else:
        raise AssertionError("missing KeyError on a new key")


def main():
    assert run(forbidden, forbidden, ()) == ()
    verify(int, str, (b"32",))
    units = (b"1", b"10", b"11", b"20", b"21")
    assert run(lambda b: (int(b) + 9) // 10, lambda c: 2 + 3 * c, units) == (5, 5, 8, 8, 11)
    mixed_cases()
    traffic()
    failures()
    print("Ordered two-stage checks passed")


if __name__ == "__main__":
    main()
