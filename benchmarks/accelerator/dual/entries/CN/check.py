"""Independent value and callback-order checks for two ordered stages."""

import candidate


def exact(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want


def identity(value):
    return value


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    exact(candidate.run(prepare, finish, items), expected)


def tile_orders():
    def quantity(row):
        return int(row.split()[-1])

    def cartons(count):
        return (count + 11) // 12

    samples = ("ochre 25", "sand 12", "ink 0", "slate 25")
    exact(candidate.run(quantity, cartons, samples), (3, 1, 0, 3))
    exact(candidate.run(quantity, cartons, ()), ())
    exact(candidate.run(quantity, cartons, ("ochre 13",)), (2,))
    rows = tuple(f"job{i} {i % 7 + 11}" for i in range(600))
    calls = []

    def counted(value):
        calls.append(value)
        return cartons(value)

    for _ in range(2):
        calls.clear()
        actual = candidate.run(quantity, counted, rows)
        exact(actual, tuple(cartons(quantity(row)) for row in rows))
        assert calls == list(range(11, 18))


def traffic():
    assert hash(-1) == hash(-2)
    collisions = (-1, -2, 2 ** 300, -(2 ** 320), 0, 4)
    compare(identity, lambda v: v * v + v, collisions * 50)
    different = tuple(range(10000))
    repeats = (0, -1, 22, -1, 0, 3) * 1600
    for values in (different, repeats, different + repeats, repeats + different):
        compare(identity, lambda n: n * 2 + 1, values)
    mixed = (0, False, 0.0, True, 1, 1.0, "x", b"x", "", b"", None)
    compare(identity, identity, mixed * 120)
    answers = (0, False, None, "x", b"x")
    compare(lambda n: n % len(answers), answers.__getitem__, different)
    # Adjacent hits keep the index active across multiple table clears.
    series = []
    for n in range(3000):
        for value in (n, str(n), str(n).encode("ascii")):
            series.extend((value, value))
    compare(identity, identity, tuple(series))


def forbidden(*args):
    raise AssertionError("unexpected operation on a supplied object")


class HostileMeta(type):
    __hash__ = __eq__ = __ne__ = __bool__ = forbidden


class Opaque(metaclass=HostileMeta):
    __slots__ = ()
    __hash__ = None
    __repr__ = __eq__ = __ne__ = __bool__ = __getattribute__ = forbidden


class SpecialInt(int):
    __hash__ = __eq__ = __ne__ = __int__ = __bool__ = forbidden


class SpecialText(str):
    __hash__ = __eq__ = __ne__ = __str__ = __bool__ = forbidden


class SpecialBytes(bytes):
    __hash__ = __eq__ = __ne__ = __bytes__ = __bool__ = forbidden


def opaque():
    values = (Opaque(), SpecialInt(1), SpecialText("x"), SpecialBytes(b"x"),
              False, None, 1.0) * 80
    events = []

    def prepare(value):
        events.append("prepare")
        return value

    def finish(value):
        events.append("finish")
        return value

    result = candidate.run(prepare, finish, values)
    assert type(result) is tuple and len(result) == len(values)
    assert all(x is y for x, y in zip(result, values))
    assert events == ["prepare", "finish"] * len(values)
    marker = Opaque()
    output = candidate.run(lambda x: 7, lambda x: marker, values)
    assert len(output) == len(values) and all(x is marker for x in output)
    varied = (1, SpecialInt(1), "x", SpecialText("x"), b"x", SpecialBytes(b"x")) * 50
    result = candidate.run(identity, identity, varied)
    assert all(type(x) is type(y) for x, y in zip(result, varied))


def check_error(n, at, stage, error):
    events = []

    def prepare(x):
        events.append(("prepare", x))
        if stage == "prepare" and x == at:
            raise error
        return x

    def finish(x):
        events.append(("finish", x))
        if stage == "finish" and x == at:
            raise error
        return x + 1

    try:
        candidate.run(prepare, finish, tuple(range(n)))
    except Exception as caught:
        if type(error) is StopIteration:
            assert type(caught) is RuntimeError
        else:
            assert caught is error
    else:
        raise AssertionError("missing callback failure")
    expected = [(s, i) for i in range(at) for s in ("prepare", "finish")]
    expected.append(("prepare", at))
    if stage == "finish":
        expected.append(("finish", at))
    assert events == expected


def failure_after_hits():
    events = []
    failure = KeyError("unavailable")

    def prepare(x):
        events.append(("prepare", x))
        return x // 2

    def finish(key):
        events.append(("finish", key))
        if key == 2:
            raise failure
        return None

    try:
        candidate.run(prepare, finish, tuple(range(100)))
    except KeyError as caught:
        assert caught is failure
    else:
        raise AssertionError("missing KeyError after reuse")
    assert events == [("prepare", 0), ("finish", 0), ("prepare", 1),
                      ("prepare", 2), ("finish", 1), ("prepare", 3),
                      ("prepare", 4), ("finish", 2)]


def main():
    tile_orders()
    traffic()
    opaque()
    failure_after_hits()
    # Include direct, indexed and bypassed positions, including their ends.
    for size, stops in ((1, (0,)), (10, (0, 9)), (32, (0, 31)),
                        (520, (1, 31, 32, 33, 159, 160, 191, 192, 448, 519))):
        for at in stops:
            for stage in ("prepare", "finish"):
                for error in (StopIteration, KeyError, ValueError):
                    check_error(size, at, stage, error("aborted"))
    print("PASS values, reuse, resets, mixed and opaque data, ordered failures")


if __name__ == "__main__":
    main()
