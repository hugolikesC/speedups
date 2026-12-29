"""Independent ordered evaluation and adversarial type checks."""

from candidate import run


def same(x):
    return x


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    actual = run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for got, want in zip(actual, expected):
        assert type(got) is type(want)
        assert got == want


def labels():
    tickets = ("oak:1", "oak:2", "birch:3", "oak:4", "birch:5", "pine:6")
    expected = ("OAK", "OAK", "BIRCH", "OAK", "BIRCH", "PINE")
    events = []

    def prepare(ticket):
        events.append(ticket)
        return ticket.partition(":")[0]

    def finish(wood):
        events.append(wood)
        return wood.upper()

    for _ in range(2):
        events.clear()
        answer = run(prepare, finish, tickets)
        assert answer == expected
        assert events == ["oak:1", "oak", "oak:2", "birch:3", "birch",
                          "oak:4", "birch:5", "pine:6", "pine"]


def traffic():
    compare(same, same, ())
    compare(same, same, ("single",))
    numbers = tuple(range(10_000))
    compare(lambda n: n - 4000, lambda k: k * k, numbers)
    compare(lambda n: n // 41, str, numbers)
    compare(lambda n: str(n % 37), int, numbers)
    compare(lambda n: bytes((n % 17,)), bytes.hex, numbers)
    compare(same, str, (2, 3, 2) + numbers + (100, 101) * 300)
    # Continue interleaved hits through the table bound and then change type.
    many = tuple(v for x in range(2, 4300) for v in (0, x))
    compare(same, str, (0, 1, 0) + many + ("x", "y", "x") * 20)

    assert hash(-1) == hash(-2)
    huge = 1 << 181
    distinct = {-1: False, -2: 0, huge: None, -huge: b""}
    compare(same, distinct.__getitem__, (-1, -2, -1, huge, -huge, huge, -2) * 20)


def forbidden(*args):
    raise AssertionError("unexpected user object operation")


class Meta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=Meta):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __bool__ = __repr__ = __str__ = forbidden


class Number(int, metaclass=Meta):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Text(str):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Raw(bytes):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


def mixed():
    other = (True, 1.0, None, Number(1), Text("1"), Raw(b"1"), Opaque(), (Opaque(),))
    inputs = ((1, 2, 1) + other + ("1", "2", "1", b"1", b"2", b"1", "1", b"1")) * 5
    tags = (int, bool, float, type(None), Number, Text, Raw, Opaque, tuple, str, bytes)

    def classify(x):
        for i, tag in enumerate(tags):
            if type(x) is tag:
                return i
        raise AssertionError("unexpected type")

    compare(same, classify, inputs)
    compare(classify, str, inputs)
    opaque = run(same, lambda x: Opaque(), (1, 1, 2, 1, 2, 3, 1))
    assert type(opaque) is tuple and len(opaque) == 7
    assert all(type(x) is Opaque for x in opaque)
    for key in other:
        visits = []

        def finish(x):
            visits.append(type(x))
            return None

        assert run(same, finish, (key,) * 10) == (None,) * 10
        assert len(visits) == 10


def failures():
    for where in ("prepare", "finish"):
        for bad in (0, 1, 2):
            for error in (KeyError, ValueError, StopIteration):
                problem = error("intentional")
                events = []

                def call(stage, x):
                    events.append((stage, x))
                    if where == stage and x == bad:
                        raise problem
                    return x

                items = (0,) if bad == 0 else (0, 1, 0, 1, 2, 3)
                try:
                    run(lambda x: call("prepare", x), lambda x: call("finish", x), items)
                except RuntimeError as wrapped:
                    assert error is StopIteration and wrapped.__cause__ is problem
                except (KeyError, ValueError) as raised:
                    assert raised is problem and raised.__context__ is None
                else:
                    raise AssertionError("lost exception")
                prior = []
                if bad >= 1:
                    prior.extend([("prepare", 0), ("finish", 0)])
                if bad == 2:
                    prior.extend([("prepare", 1), ("finish", 1),
                                  ("prepare", 0), ("prepare", 1)])
                prior.append(("prepare", bad))
                if where == "finish":
                    prior.append(("finish", bad))
                assert events == prior


if __name__ == "__main__":
    labels()
    traffic()
    mixed()
    failures()
    print("ok")
