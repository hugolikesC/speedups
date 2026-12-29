"""Value, type, reuse and sequencing checks for the two-stage map."""

import candidate


def forbidden(*args):
    raise AssertionError("inspected an ineligible value or its type")


class HostileType(type):
    __hash__ = __eq__ = __ne__ = __bool__ = forbidden


class Opaque(metaclass=HostileType):
    __slots__ = ()
    __hash__ = __eq__ = __ne__ = __bool__ = __repr__ = __str__ = forbidden


class Number(int, metaclass=HostileType):
    __slots__ = ()
    __hash__ = __eq__ = __ne__ = __bool__ = __int__ = forbidden


class Text(str, metaclass=HostileType):
    __slots__ = ()
    __hash__ = __eq__ = __ne__ = __bool__ = __str__ = forbidden


class Binary(bytes, metaclass=HostileType):
    __slots__ = ()
    __hash__ = __eq__ = __ne__ = __bool__ = __bytes__ = forbidden


class Frozen:
    __slots__ = ()
    __hash__ = None


def same(x):
    return x


def pack(count):
    return (count + 5) // 6


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    result = candidate.run(prepare, finish, items)
    assert type(result) is tuple and len(result) == len(items)
    for x, y in zip(result, expected):
        assert type(x) is type(y) and x == y


def examples():
    orders = ("A/12", "B/13", "C/12", "D/0")

    def units(order):
        return int(order.partition("/")[2])

    assert candidate.run(units, pack, orders) == (2, 3, 2, 0)
    compare(units, pack, ())
    compare(units, pack, orders[:1])
    compare(units, pack, orders * 2400)
    compare(same, pack, tuple(range(10500)))
    compare(same, same, (b"shelf",) * 200)
    compare(str.upper, len, ("green", "RED", "green") * 2000)
    assert hash(-1) == hash(-2)
    compare(same, same, (-1, -2, 1 << 200, -(1 << 200)) * 400)
    compare(lambda i: -1 if i % 2 else -2, same, tuple(range(1000)))


def transitions():
    # A repeated intermediate appears after unrelated records within a block.
    items = tuple(range(3900))
    calls = []

    def key(i):
        if 1100 <= i < 2700:
            return -1 - i % 47
        return i

    def observe(x):
        calls.append(x)
        return x * x

    expected = tuple(key(i) ** 2 for i in items)
    for _ in range(2):
        calls.clear()
        assert candidate.run(key, observe, items) == expected
        assert calls[0] == 0 and calls[-1] == items[-1]
        assert 0 < calls.count(-1) < sum(key(i) == -1 for i in items)
    compare(key, abs, items[::-1])
    compare(lambda i: i % 131, lambda x: (None, False, 0, True, 1)[x % 5], items)

    # Sparse evidence from a long distinct stretch can help the next group.
    calls.clear()
    cycle = tuple(range(8192))
    assert candidate.run(lambda i: i % 4096, observe, cycle) == tuple(
        (i % 4096) ** 2 for i in cycle)
    assert calls.count(0) == 1

    def pairs(i):
        j = i // 2
        if j % 3 == 0:
            return j
        if j % 3 == 1:
            return str(j)
        return str(j).encode("ascii")

    # Sustained hits keep insertion active across multiple table clearings.
    compare(pairs, same, tuple(range(17000)))


def mixed():
    bad = (Opaque(), Number(1), Text("x"), Binary(b"x"), Frozen(), True, 1.0)
    keys = (1, b"x", "x") + bad

    def marker(x):
        for i, sample in enumerate(keys):
            if type(x) is type(sample):
                return i
        raise AssertionError("unknown type")

    compare(same, marker, keys * 110)
    compare(lambda i: keys[i % len(keys)], marker, tuple(range(900)))
    for invalid in bad:
        compare(same, marker, (invalid,) * 40)
        # Repeats in the sample must not authorize hashing a hidden subclass.
        compare(same, marker, (1,) * 39 + (invalid,) + (1,) * 100)
    for source in ("x", b"x"):
        compare(same, marker, (source,) * 200 + bad + (source,) * 200)
    compare(same, marker, (1, b"x", "x") * 300)
    result = candidate.run(lambda x: x % 2, lambda _: Opaque(), tuple(range(200)))
    assert type(result) is tuple and len(result) == 200
    assert all(type(x) is Opaque for x in result)

    def visit(x):
        visits.append(type(x))
        return x

    visits = []
    candidate.run(visit, visit, bad * 12)
    assert len(visits) == 24 * len(bad)


def errors():
    # Fail on the short path, a lookup, a direct gap and a later group.
    for size, fail_at in ((3, 2), (16, 0), (32, 31), (33, 32), (64, 63),
                          (65, 64), (180, 9), (180, 42), (4100, 4096)):
        for stage in ("prepare", "finish"):
            for error in (StopIteration("stop"), KeyError("missing"), ValueError("bad")):
                events = []

                def prepare(i):
                    events.append(("prepare", i))
                    if i == fail_at and stage == "prepare":
                        raise error
                    return i

                def finish(i):
                    events.append(("finish", i))
                    if i == fail_at and stage == "finish":
                        raise error
                    return -i

                try:
                    candidate.run(prepare, finish, tuple(range(size)))
                except (RuntimeError, KeyError, ValueError) as caught:
                    if type(error) is StopIteration:
                        assert type(caught) is RuntimeError
                    else:
                        assert caught is error
                else:
                    raise AssertionError("callback error lost")
                expected = [(s, i) for i in range(fail_at)
                            for s in ("prepare", "finish")]
                expected.append(("prepare", fail_at))
                if stage == "finish":
                    expected.append(("finish", fail_at))
                assert events == expected

    events = []

    def first(i):
        events.append(("p", i))
        return i // 2

    def second(j):
        events.append(("f", j))
        if j == 1:
            raise KeyError("application")
        return None

    try:
        candidate.run(first, second, tuple(range(20)) * 100)
    except KeyError as caught:
        assert caught.args == ("application",)
    else:
        raise AssertionError("cached path lost a KeyError")
    assert events == [("p", 0), ("f", 0), ("p", 1), ("p", 2), ("f", 1)]


if __name__ == "__main__":
    examples()
    transitions()
    mixed()
    errors()
    print("Passed value, ordering, type, reuse and error checks")
