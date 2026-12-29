"""Check output, callback order and the boundary of permissible reuse."""

import sys

import candidate


def same(x):
    return x


def compare(items, prepare, finish):
    expected = tuple(finish(prepare(x)) for x in items)
    result = candidate.run(prepare, finish, items)
    assert type(result) is tuple and len(result) == len(expected)
    for got, want in zip(result, expected):
        assert type(got) is type(want) and got == want


def examples():
    # Twelve numbered tickets fit on a sheet. The print queue numbers from 1.
    tickets = (0, 11, 12, 35, 36, 7)
    labels = ("sheet 1", "sheet 1", "sheet 2", "sheet 3", "sheet 4", "sheet 1")
    assert candidate.run(lambda x: x // 12, lambda y: f"sheet {y + 1}", tickets) == labels
    assert candidate.run(same, same, ()) == ()
    assert candidate.run(str, len, (81,)) == (2,)
    for n in (2, 15, 16, 17, 127, 128, 129, 8193):
        items = tuple(range(n))
        compare(items, lambda x: x + 1, lambda x: 3 * x)
        compare(items, lambda x: x // 4, lambda x: None if x % 2 else False)
        compare(items, lambda x: str(x % 7), str.encode)
        compare(items, lambda x: bytes([x % 7]), bytes.hex)
        compare((5,) * n, same, lambda x: x - 9)

    period = tuple(range(4096))
    compare(period * 4 + (0, 1, 2), lambda x: x % 23, str)
    compare((b"x", b"y") * 500 + (b"z",), bytes.upper, bytes.hex)
    compare(("A", "B", "B", "C") * 500, str.lower, str.encode)
    compare(tuple(i // 3 for i in range(15000)), same, lambda x: -x)

    p = sys.hash_info.modulus
    collisions = (0, p, -p, 2 * p, -1, -2, 1 << 213)
    compare(tuple(range(4096)), lambda i: collisions[i % len(collisions)], str)
    # A repetitive prefix admits the lookup before the distinct key limit.
    keys = (2, 7, 9) * 600 + tuple(range(100, 9010)) + (2, 4300, 9009) * 17
    compare(tuple(range(len(keys))), keys.__getitem__, lambda x: 2 * x)


def traces():
    events = []

    def prepare(x):
        events.append(("p", x))
        return x

    def finish(x):
        events.append(("f", x))
        return x + 1

    cold = tuple(range(256))
    assert candidate.run(prepare, finish, cold) == tuple(range(1, 257))
    assert events == [(stage, x) for x in cold for stage in ("p", "f")]

    for _ in range(2):
        events.clear()
        period = (4, 9, 2)
        values = period * 60 + (4,)
        assert candidate.run(prepare, finish, values) == (5, 10, 3) * 60 + (5,)
        assert events == [(stage, x) for x in period for stage in ("p", "f")]

    events.clear()
    pairs = tuple(i // 2 for i in range(500))
    assert candidate.run(prepare, finish, pairs) == tuple(x + 1 for x in pairs)
    assert events == [(stage, x) for x in range(250) for stage in ("p", "f")]

    for rule in (lambda x: x % 5, lambda x: x // 5):
        events.clear()

        def project(x):
            events.append(("p", x))
            return rule(x)

        got = candidate.run(project, finish, cold)
        assert got == tuple(rule(x) + 1 for x in cold)
        order = []
        finished = set()
        for x in cold:
            order.append(("p", x))
            if rule(x) not in finished:
                order.append(("f", rule(x)))
                finished.add(rule(x))
        assert events == order


def forbidden(*args):
    raise AssertionError("an opaque object was inspected")


class TrapType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=TrapType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden
    __bool__ = __str__ = __bytes__ = __repr__ = __int__ = forbidden
    __getattribute__ = forbidden


class UserInt(Opaque, int):
    pass


class UserText(Opaque, str):
    pass


class UserBytes(Opaque, bytes):
    pass


class Unhashable(Opaque):
    __hash__ = None


def unusual_types():
    opaque = (Opaque(), Unhashable(), UserInt(1), UserText("x"), UserBytes(b"x"))
    others = (True, False, 1.0, -0.0, None) + opaque
    events = []

    def first(x):
        events.append("p")
        return x

    def second(x):
        events.append("f")
        return x

    for data in (others * 9, opaque * 12):
        events.clear()
        result = candidate.run(first, second, data)
        assert type(result) is tuple and len(result) == len(data)
        assert all(x is y for x, y in zip(data, result))
        assert events == ["p", "f"] * len(data)

    for key in (1, "x", b"x"):
        for head in ((key,) * 63, (key, key, key, key + key) * 16):
            mixed = head + (1, True, b"x", "x") + others + head + others
            for prepare, items in ((same, mixed), (mixed.__getitem__, tuple(range(len(mixed))))):
                result = candidate.run(prepare, same, items)
                assert type(result) is tuple and len(result) == len(mixed)
                for got, want in zip(result, mixed):
                    assert type(got) is type(want)
                    if type(want) is int or type(want) is bytes or type(want) is str:
                        assert got == want
                    else:
                        assert got is want

    token = Opaque()
    values = candidate.run(lambda x: x % 2, lambda x: token, tuple(range(240)))
    assert all(value is token for value in values)


def errors():
    jobs = [(-1,), (3, -1, 800), (3, -1) * 24]
    for head in ((), (3,), tuple(range(17)), tuple(range(180)),
                 (1, 2, 1, 3) * 80, (5,) * 150):
        jobs.append(head + (-1,) + (800,) * 33)
    for job in jobs:
        for stage in ("p", "f"):
            for failure in (KeyError, StopIteration, ValueError):
                events = []
                original = failure("bad request")

                def prepare(x):
                    events.append(("p", x))
                    if stage == "p" and x == -1:
                        raise original
                    return x

                def finish(x):
                    events.append(("f", x))
                    if stage == "f" and x == -1:
                        raise original
                    return x

                try:
                    candidate.run(prepare, finish, job)
                except Exception as exc:
                    if failure is StopIteration:
                        assert type(exc) is RuntimeError
                    else:
                        assert exc is original
                    assert events[-1] == (stage, -1)
                    assert ("p", 800) not in events
                else:
                    raise AssertionError("callback failure was lost")


if __name__ == "__main__":
    examples()
    traces()
    unusual_types()
    errors()
    print("Ordered two-stage map checks passed.")
