"""Ordered reference calculations and adversarial key checks."""

import candidate


def same(answer, expected):
    assert type(answer) is tuple and len(answer) == len(expected)
    for got, want in zip(answer, expected):
        assert type(got) is type(want) and got == want


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    same(candidate.run(prepare, finish, items), expected)


def identity(x):
    return x


def forbidden(*args):
    raise AssertionError("unexpected object operation")


def trays(pieces):
    return (pieces + 11) // 12


def ticket(count):
    return f"T{count:02d} ({12 * count} slots)"


def examples():
    same(candidate.run(forbidden, forbidden, ()), ())
    same(candidate.run(trays, ticket, (13,)), ("T02 (24 slots)",))
    orders = (1, 12, 13, 24, 25, 0)
    expected = ("T01 (12 slots)", "T01 (12 slots)", "T02 (24 slots)",
                "T02 (24 slots)", "T03 (36 slots)", "T00 (0 slots)")
    same(candidate.run(trays, ticket, orders * 40), expected * 40)

    # No two raw numbers are the same. Check the new table on each call.
    inputs = tuple(range(10000))
    results = (None, False, 0, "", b"", (), True)
    finished = []

    def label(key):
        finished.append(key)
        return results[key]

    for _ in range(2):
        finished.clear()
        answer = candidate.run(lambda x: x % 7, label, inputs)
        same(answer, tuple(results[x % 7] for x in inputs))
        assert finished == list(range(7))

    compare(identity, ticket, inputs)
    compare(identity, ticket, (17,) * 10000)

    # An all-distinct prefix must not disable reuse for the rest of the call.
    suffix = []

    def record(key):
        if key == -1:
            suffix.append(key)
        return key

    answer = candidate.run(lambda i: i if i < 1024 else -1, record, inputs)
    same(answer, inputs[:1024] + (-1,) * (len(inputs) - 1024))
    assert 0 < len(suffix) < len(inputs) - 1024

    # Stay on the indexed path across capacity resets and type switches.
    def pair(i):
        key = i // 2
        return (key, str(key), str(key).encode("ascii"))[key % 3]

    compare(pair, identity, inputs)
    compare(identity, ticket, inputs[:2200] + (3,) * 3000 + inputs + (6,) * 750)
    assert hash(-1) == hash(-2)
    compare(identity, lambda x: 11 * x, (-1, -2, 0, 11, -2, -1) * 400)
    compare(identity, identity, (2**8191, -(2**8192), "x" * 256,
                                "x" * 257, b"x" * 1024, b"x" * 1025) * 70)


class GuardedType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=GuardedType):
    __slots__ = ()
    __hash__ = None
    __bool__ = __len__ = __eq__ = __ne__ = __lt__ = forbidden
    __str__ = __bytes__ = __int__ = __iter__ = forbidden


class Number(int, metaclass=GuardedType):
    __hash__ = __eq__ = __ne__ = __bool__ = bit_length = forbidden


class Text(str, metaclass=GuardedType):
    __hash__ = __eq__ = __ne__ = __bool__ = __len__ = forbidden


class Blob(bytes, metaclass=GuardedType):
    __hash__ = __eq__ = __ne__ = __bool__ = __len__ = forbidden


def unusual_values():
    row = (0, False, 0.0, Number(0), "wave", b"wave", Text("wave"),
           Blob(b"wave"), Opaque(), None)
    seen = []

    def passthrough(value):
        seen.append(type(value))
        return value

    output = candidate.run(identity, passthrough, row * 100)
    assert type(output) is tuple and len(output) == 1000
    for value, original in zip(output, row * 100):
        assert type(value) is type(original)
    for kind in (bool, float, Number, Text, Blob, Opaque, type(None)):
        assert sum(t is kind for t in seen) == 100
    for kind in (int, str, bytes):
        assert sum(t is kind for t in seen) == 1

    # Raw values and cached output may both be opaque and unhashable.
    result = candidate.run(lambda value: "fixed", lambda key: Opaque(),
                           tuple(Opaque() for _ in range(300)))
    assert type(result) is tuple and len(result) == 300
    assert all(type(value) is Opaque for value in result)


def admission():
    # Probe the exact width edges with hits of another key between misses.
    for small, large in ((-(2**8191), -(2**8192)),
                         ("\U0001f3a8" * 256, "\U0001f3a8" * 257),
                         (b"z" * 1024, b"z" * 1025)):
        calls = []

        def convert(value):
            calls.append(value)
            return value

        batch = (small, large) * 80
        same(candidate.run(identity, convert, batch), batch)
        same(tuple(calls), (small,) + (large,) * 80)


def failure(stage, failure_at, error, n):
    events = []

    def enter(label, value):
        events.append((label, value))
        if label == stage and value == failure_at:
            raise error
        return value

    try:
        candidate.run(lambda item: enter("prepare", item),
                      lambda key: enter("finish", key), tuple(range(n)))
    except Exception as exc:
        if type(error) is StopIteration:
            assert type(exc) is RuntimeError
        else:
            assert exc is error
    else:
        raise AssertionError("missing callback error")
    expected = [(s, i) for i in range(failure_at) for s in ("prepare", "finish")]
    expected.append(("prepare", failure_at))
    if stage == "finish":
        expected.append(("finish", failure_at))
    assert events == expected


def error_order():
    # Short direct call, indexed loop, direct span, resumed loop, final item.
    for at, n in ((0, 1), (2, 5), (31, 64), (82, 600), (138, 600), (999, 1000)):
        for stage in ("prepare", "finish"):
            for error in (KeyError("part"), StopIteration(), ValueError("part")):
                failure(stage, at, error, n)

    # Repeated keys must not pull a later preparation ahead of a failing finish.
    events = []
    missing = KeyError("missing ticket")

    def pair(i):
        events.append(("p", i))
        return i // 2

    def print_ticket(pair_id):
        events.append(("f", pair_id))
        if pair_id == 2:
            raise missing
        return None

    try:
        candidate.run(pair, print_ticket, tuple(range(120)))
    except KeyError as exc:
        assert exc is missing
    else:
        raise AssertionError("missing KeyError")
    assert events == [("p", 0), ("f", 0), ("p", 1), ("p", 2),
                      ("f", 1), ("p", 3), ("p", 4), ("f", 2)]


if __name__ == "__main__":
    examples()
    unusual_values()
    admission()
    error_order()
    print("Passed ordered results, reuse, reset, opaque value and error checks")
