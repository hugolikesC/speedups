"""Deterministic checks for a first-call two-stage map."""

from sys import hash_info

from candidate import run


def same(x):
    return x


def typed(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want)
        if type(want) is not Opaque:
            assert got == want


def carton_example():
    tickets = (b"A|13", b"B|24", b"C|0", b"D|1", b"E|13",
               b"F|24", b"G|1", b"H|25", b"I|0")
    seen = []

    def units(ticket):
        return int(ticket.partition(b"|")[2])

    def cartons(count):
        seen.append(count)
        return (count + 11) // 12

    typed(run(units, cartons, tickets), (2, 2, 0, 1, 2, 2, 1, 3, 0))
    assert seen == [13, 24, 0, 1, 25]


def forbidden(*args):
    raise AssertionError("unexpected operation on an opaque value")


class Guard(type):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Opaque(metaclass=Guard):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __bool__ = __repr__ = __str__ = forbidden
    __getitem__ = __len__ = __iter__ = __lt__ = forbidden


class Number(int, metaclass=Guard):
    __eq__ = __ne__ = __hash__ = __int__ = __bool__ = forbidden


class Text(str, metaclass=Guard):
    __eq__ = __ne__ = __hash__ = __str__ = __bool__ = forbidden


class Data(bytes, metaclass=Guard):
    __eq__ = __ne__ = __hash__ = __bytes__ = __bool__ = forbidden


class Identity:
    __getattribute__ = forbidden

    def __call__(self, x):
        return x


def mark(x):
    t = type(x)
    for index, known in enumerate((int, bool, float, str, bytes, Number, Text, Data, Opaque)):
        if t is known:
            return index
    return -1


def mixed():
    values = (1, True, 1.0, "one", b"one", Number(1), Text("one"),
              Data(b"one"), Opaque(), None)
    wanted = (0, 1, 2, 3, 4, 5, 6, 7, 8, -1)
    for j in range(len(values)):
        prefix = (values[j],) * 3
        batch = prefix + values * 5
        answers = (wanted[j],) * 3 + wanted * 5
        typed(run(Identity(), mark, batch), answers)
        # Distinct integers produce mixed, occasionally unhashable intermediates.
        typed(run(batch.__getitem__, mark, tuple(range(len(batch)))), answers)

    for first, second in ((Opaque(), 5), (5, Opaque()), ("one", b"one"),
                          (1, True), (Data(b"x"), b"x")):
        calls = []

        def constant(value):
            calls.append(type(value))
            return 11

        inputs = (first, second) * 32
        typed(run(constant, same, inputs), (11,) * len(inputs))
        assert len(calls) == len(inputs)
        assert all(t is type(x) for t, x in zip(calls, inputs))

    outputs = (None, False, 0, Opaque(), b"one", "one")
    keys = (0, 0, 0, 1, 2, 3, 4, 5) * 50
    typed(run(same, outputs.__getitem__, keys), tuple(outputs[i] for i in keys))


def combinations():
    def as_bytes(x):
        return str(x).encode("ascii")

    forms = (int, str, as_bytes)
    numbers = (0, 0, 0, 1, 7, 2, 4, 8, 6, 9, 8, 3, 6, 5)
    for raw in forms:
        for middle in forms:
            for final in forms:
                batch = tuple(map(raw, numbers))

                def prepare(x):
                    return middle(int(x) % 4)

                def finish(y):
                    return final(10 - int(y))

                typed(run(prepare, finish, batch), tuple(final(10 - i % 4) for i in numbers))

    # No eligible keys, even after the direct path's length limit.
    opaque = (Opaque(),) * 100
    typed(run(Identity(), Identity(), opaque), opaque)
    # An eligible intermediate can first appear late in a mixed batch.
    late = opaque + (0, 1, 0, 1, 0)
    typed(run(same, mark, late), (8,) * 100 + (0,) * 5)


def bulk():
    distinct = tuple(range(10_001))
    typed(run(same, lambda i: 3 * i, distinct), tuple(3 * i for i in distinct))
    calls = []

    def repeated_middle(i):
        return b"k%d" % (i % 23)

    def finish(tag):
        calls.append(tag)
        return tag.upper()

    typed(run(repeated_middle, finish, distinct),
          tuple(b"K%d" % (i % 23) for i in distinct))
    assert calls == [b"k%d" % i for i in range(23)]

    # Full tables, first misses beyond capacity and returning older keys.
    hot = (0, 0, 0) + distinct + distinct[::-1] + (0, 0)
    typed(run(same, lambda x: x + 1, hot), tuple(i + 1 for i in hot))
    typed(run(same, lambda x: x - 1, hot), tuple(i - 1 for i in hot))
    typed(run(same, same, tuple(range(4096)) * 3), tuple(range(4096)) * 3)

    p = hash_info.modulus
    keys = (-1, -1, -2, p, -p, 2 * p, 0, 1 << 2000, 1 - p) * 200
    typed(run(same, lambda i: -i, keys), tuple(-i for i in keys))

    # Equal bytes built separately should allow both stages to be skipped.
    events = []

    def note(x):
        events.append(x)
        return x

    records = tuple(bytes(bytearray(b"green")) for _ in range(9001))
    typed(run(note, note, records), records)
    assert events == [b"green"] * 3


def error_order():
    for items in ((0,), (0, 1, 2, 3, 4), tuple(range(20)), (0, 0, 0) + tuple(range(1, 14))):
        bad = 0 if len(items) == 1 else 2
        for stage in ("prepare", "finish"):
            for error_type in (KeyError, ArithmeticError, StopIteration):
                error = error_type("application failure")
                events = []

                def step(name, x):
                    events.append((name, x))
                    if name == stage and x == bad:
                        raise error
                    return x

                try:
                    run(lambda x: step("prepare", x), lambda x: step("finish", x), items)
                except Exception as caught:
                    if error_type is StopIteration:
                        assert type(caught) is RuntimeError
                    else:
                        assert caught is error
                else:
                    raise AssertionError("callback failure was swallowed")
                expected = []
                for i in range(bad + 1):
                    expected.append(("prepare", i))
                    if i < bad or stage == "finish":
                        expected.append(("finish", i))
                    if i == 0 and items[:2] == (0, 0):
                        expected.append(("prepare", 0))
                assert events == expected


if __name__ == "__main__":
    typed(run(forbidden, forbidden, ()), ())
    typed(run(same, same, (Opaque(),)), (Opaque(),))
    for size in range(2, 11):
        inputs = ((None, False, 0, "one", b"one") * 2)[:size]
        typed(run(same, same, inputs), inputs)
    carton_example()
    mixed()
    combinations()
    bulk()
    error_order()
    print("All two-stage map checks passed.")
