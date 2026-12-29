"""Order, value and type checks for first-call composition."""

from sys import hash_info

from candidate import run


def identity(x):
    return x


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    actual = run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want)
        assert got == want


def examples():
    def shelf(code):
        return code // 100

    def label(number):
        return "Shelf %02d" % number

    assert run(shelf, label, (301, 346, 517, 398)) == (
        "Shelf 03", "Shelf 03", "Shelf 05", "Shelf 03")
    compare(shelf, label, ())
    compare(shelf, label, (301,))
    compare(shelf, label, tuple(range(2200)))
    compare(identity, label, tuple(range(6000)))
    compare(shelf, label, (301, 346, 301, 517) * 600)
    compare(identity, abs, tuple((i % 19 - 9) * hash_info.modulus for i in range(512)))

    # Unique inputs and repeated intermediate strings. Observe resolution order.
    events = []

    def read(x):
        events.append(("read", x))
        return str(x // 100)

    def print_shelf(number):
        events.append(("print", number))
        return "Shelf " + number

    items = tuple(range(300, 340))
    expected = [("read", 300), ("print", "3")] + [("read", x) for x in items[1:]]
    for _ in range(2):
        events.clear()
        assert run(read, print_shelf, items) == ("Shelf 3",) * len(items)
        assert events == expected


def mixed():
    values = (0, False, 0.0, 1, True, -0.0, "x", b"x", "x", b"x", None, 1 << 200)

    def classify(x):
        if type(x) is int:
            return x - 1
        if type(x) is bool:
            return False
        if type(x) is str:
            return x.upper()
        if type(x) is bytes:
            return x.upper()
        if type(x) is float:
            return x.hex()
        return None

    compare(identity, classify, values * 50)
    compare(lambda i: values[i % len(values)], classify, tuple(range(1400)))
    # More distinct keys than either shared budget, alternating all three types.
    keys = tuple(v for i in range(1550) for v in (i, str(i), str(i).encode()))
    compare(identity, classify, (2, 2) + keys + keys[::-1])
    compare(identity, classify, keys + keys[::-1])


def forbidden(*args, **kwargs):
    raise AssertionError("unsupported value inspected")


class StrictMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=StrictMeta):
    __getattribute__ = __bool__ = __len__ = __str__ = __repr__ = forbidden
    __hash__ = __eq__ = __ne__ = __lt__ = forbidden


class OtherInt(int, metaclass=StrictMeta):
    __hash__ = __eq__ = __ne__ = __int__ = forbidden


class OtherString(str, metaclass=StrictMeta):
    __hash__ = __eq__ = __ne__ = __str__ = forbidden


class OtherBytes(bytes, metaclass=StrictMeta):
    __hash__ = __eq__ = __ne__ = __bytes__ = forbidden


class Unhashable:
    __hash__ = None
    __eq__ = forbidden


class QuietIdentity:
    __getattribute__ = forbidden

    def __call__(self, x):
        return x


def hostile():
    unsupported = (Opaque(), OtherInt(5), OtherString("k"), OtherBytes(b"k"), Unhashable())
    visited = []

    def finish(value):
        visited.append(type(value))
        return Opaque()

    items = unsupported * 10
    actual = run(QuietIdentity(), finish, items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert len(visited) == len(items)
    assert all(t is type(x) for t, x in zip(visited, items))
    assert all(type(result) is Opaque for result in actual)
    mixed_items = (1, "k", b"k") + unsupported
    compare(lambda i: mixed_items[i % len(mixed_items)], lambda x: type(x) is int,
            tuple(range(250)))
    compare(QuietIdentity(), QuietIdentity(), (b"a", "a", 1, 1) * 100)
    cached = run(identity, lambda x: Opaque(), (17,) * 100)
    assert len(cached) == 100 and all(type(v) is Opaque for v in cached)


def errors():
    for size in (4, 65):
        for stage in ("prepare", "finish"):
            for error in (StopIteration("stop"), KeyError("key"), ValueError("bad")):
                events = []

                def step(name, i):
                    events.append((name, i))
                    if i == 2 and name == stage:
                        raise error
                    return i

                try:
                    run(lambda x: step("prepare", x), lambda x: step("finish", x),
                        tuple(range(size)))
                except Exception as exc:
                    if type(error) is StopIteration:
                        assert type(exc) is RuntimeError
                    else:
                        assert exc is error
                else:
                    raise AssertionError("missing callback error")
                expected = [("prepare", 0), ("finish", 0), ("prepare", 1),
                            ("finish", 1), ("prepare", 2)]
                if stage == "finish":
                    expected.append(("finish", 2))
                assert events == expected


if __name__ == "__main__":
    examples()
    mixed()
    hostile()
    errors()
    print("All composition checks passed.")
