"""Differential checks for ordered evaluation and type-safe reuse."""

from itertools import product
from sys import hash_info

from candidate import run


def identity(x):
    return x


def verify(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    verify(run(prepare, finish, items), expected)


def example():
    parts = (201, 208, 105, 201, 212, 206, 105)
    labels = run(lambda part: part // 100, lambda row: f"Aisle {row:02d}", parts)
    verify(labels, ("Aisle 02", "Aisle 02", "Aisle 01", "Aisle 02",
                    "Aisle 02", "Aisle 02", "Aisle 01"))
    verify(run(identity, identity, ()), ())
    verify(run(identity, identity, (False,)), (False,))
    verify(run(identity, lambda x: None, parts), (None,) * len(parts))
    verify(run(identity, identity, parts), parts)


def deny(*args):
    raise AssertionError("inspected an ineligible value")


class HostileType(type):
    __eq__ = __ne__ = __hash__ = __bool__ = deny


class Opaque(metaclass=HostileType):
    __slots__ = ()
    __eq__ = __ne__ = __hash__ = __bool__ = __str__ = __repr__ = deny


class Unhashable(Opaque):
    __slots__ = ()
    __hash__ = None


class Number(int, metaclass=HostileType):
    __eq__ = __ne__ = __hash__ = __bool__ = __and__ = __index__ = deny


class Text(str, metaclass=HostileType):
    __eq__ = __ne__ = __hash__ = __bool__ = __str__ = __repr__ = deny


class Data(bytes, metaclass=HostileType):
    __eq__ = __ne__ = __hash__ = __bool__ = __bytes__ = __repr__ = deny


def hostile():
    events = []

    def first(item):
        events.append("p")
        return item

    def last(value):
        events.append("f")
        return False

    bad = (Number(1), Text("x"), Data(b"x"), Opaque(), Unhashable(),
           (Unhashable(),), True, False, 1.0, None, Opaque) * 5
    verify(run(first, last, bad), (False,) * len(bad))
    assert events == ["p", "f"] * len(bad)
    events.clear()
    verify(run(lambda i: bad[i], last, tuple(range(len(bad)))), (False,) * len(bad))
    assert events == ["f"] * len(bad)
    events.clear()
    verify(run(first, last, (1, Number(1), "x", Text("x"), b"x", Data(b"x"))),
           (False,) * 6)
    assert events == ["p", "f"] * 6
    events.clear()

    def shared(item):
        events.append("p")
        return b"shared"

    verify(run(shared, last, bad), (False,) * len(bad))
    assert events == ["p", "f"] + ["p"] * (len(bad) - 1)
    answers = run(lambda i: i % 2, lambda v: Opaque(), (1, 1, 2, 3, 1, 2))
    assert len(answers) == 6 and all(type(a) is Opaque for a in answers)


def locality():
    events = []

    def first(item):
        events.append(("prepare", item))
        return item // 2

    def last(value):
        events.append(("finish", value))
        return value + 10

    verify(run(first, last, (10, 11, 12, 10, 13, 13, 12, 11)),
           (15, 15, 16, 15, 16, 16, 16, 15))
    assert events == [("prepare", 10), ("finish", 5), ("prepare", 11),
                      ("prepare", 12), ("finish", 6), ("prepare", 13)]
    events.clear()
    items = tuple(range(12000))
    verify(run(lambda x: x % 7, last, items), tuple(x % 7 + 10 for x in items))
    assert events == [("finish", i) for i in range(7)]


def errors():
    for items in ((0,), (0, 1, 2), (8, 16, 0, 24, 32, 40)):
        for stage in ("p", "f"):
            for problem in (KeyError("record"), ValueError("format"), StopIteration()):
                events = []

                def step(name, x):
                    events.append((name, x))
                    if x == 0 and name == stage:
                        raise problem
                    return x

                try:
                    run(lambda x: step("p", x), lambda v: step("f", v), items)
                except Exception as exc:
                    if type(problem) is StopIteration:
                        assert type(exc) is RuntimeError and exc.__cause__ is problem
                    else:
                        assert exc is problem
                else:
                    raise AssertionError("lost callback error")
                prefix = items[:items.index(0)]
                expected = [(s, x) for x in prefix for s in ("p", "f")]
                expected.append(("p", 0))
                if stage == "f":
                    expected.append(("f", 0))
                assert events == expected


def traffic():
    pool = (0, 1, False, True, 1.0, None, b"x", "x")
    for items in product(pool, repeat=4):
        compare(identity, identity, items)
        compare(items.__getitem__, identity, (0, 1, 2, 3))

    step = hash_info.modulus << 12
    collisions = tuple(i * step for i in range(-9, 10))
    assert len({hash(x) for x in collisions}) == 1
    compare(identity, lambda x: x + 7, collisions * 12)
    compare(lambda x: collisions[x % 19], identity, tuple(range(500)))
    mixed = ("box", hash("box"), b"box", ~hash(b"box"), "box", b"box")
    compare(identity, identity, mixed * 20)
    compare(lambda i: mixed[i % 6], identity, tuple(range(400)))

    distinct = tuple(range(-5400, 5400))
    compare(lambda x: x * 3, lambda x: str(x), distinct)
    compare(lambda x: f"box{x % 12}", str.upper, distinct)
    compare(lambda x: bytes([x % 7]), bytes.hex, distinct)
    for items in (tuple(f"row{i % 8}" for i in distinct),
                  tuple(bytes([i % 9]) for i in distinct)):
        compare(lambda x: x[::-1], lambda y: y + y, items)
    runs = tuple(k for k in range(60) for _ in range(1 + 17 * (k % 11)))
    compare(lambda x: x // 6, lambda x: (x, False), runs + distinct + runs)


if __name__ == "__main__":
    example()
    hostile()
    locality()
    errors()
    traffic()
    print("Two-stage evaluation checks passed.")
