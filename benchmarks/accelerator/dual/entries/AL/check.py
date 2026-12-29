"""Differential tests for value reuse and observable call order."""

from candidate import run


def identity(x):
    return x


def verify(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    actual = run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want


def test_batches():
    # Each rack has five slots. Find its second slot from a box label.
    labels = ("P07A", "P12B", "P07C", "P00D")
    assert run(lambda x: int(x[1:3]), lambda rack: 5 * rack + 2, labels) == (37, 62, 37, 2)
    assert run(forbidden, forbidden, ()) == ()
    verify(abs, str, (-8,))
    large = tuple(range(9103))
    verify(lambda x: x + 3, lambda y: y * y, large)
    verify(identity, str.upper, ("blue",) * 9103)
    verify(identity, bytes.upper, (b"red", b"blue", b"green") * 3000)
    verify(identity, abs, (-1, -2, 1 << 400, -(1 << 400)) * 2000)
    verify(lambda x: b"sole key", bytes.upper, large)
    verify(lambda x: -1 - x % 2, lambda x: x + 5, large)
    verify(lambda x: str(x % 33), int, large)
    verify(lambda x: bytes([x % 95]), bytes.hex, large)
    verify(identity, lambda x: (False, None, 0, 1, True)[x], tuple(range(5)) * 500)
    # Build a useful table, then exhaust capacity and change traffic twice.
    burst = (4, 7, 3) * 1300
    verify(identity, str, burst + large + burst)
    verify(lambda x: x if x > 500 else 0, str, tuple(range(1024)))
    verify(identity, str, large + burst + large)
    verify(identity, str, (-1, -2) * 500)
    verify(identity, abs, (-1, -2) * 500)


def test_reuse():
    prepared, finished = [], []

    def prepare(x):
        prepared.append(x)
        return x % 4

    def finish(x):
        finished.append(x)
        return -x

    inputs = tuple(range(800))
    assert run(prepare, finish, inputs) == tuple(-(x % 4) for x in inputs)
    assert prepared == list(inputs)
    assert finished == [0, 1, 2, 3]
    prepared.clear()
    finished.clear()
    assert run(prepare, finish, (5, 2) * 400) == (-1, -2) * 400
    assert prepared == [5, 2] and finished == [1, 2]


def forbidden(*args):
    raise AssertionError("inspected an ineligible value")


class Guard(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Opaque(metaclass=Guard):
    __slots__ = ()
    __hash__ = __bool__ = __eq__ = __ne__ = __iter__ = forbidden
    __str__ = __repr__ = __bytes__ = __int__ = forbidden


class Unhashable:
    __slots__ = ()
    __hash__ = None
    __eq__ = __bool__ = forbidden


class Number(int, metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __bool__ = forbidden


class Text(str, metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __bool__ = forbidden


class Blob(bytes, metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __bool__ = forbidden


def test_types():
    examples = (1, True, 1.0, "x", b"x", Number(1), Text("x"), Blob(b"x"),
                Opaque(), Unhashable(), None, (1,), 1 + 0j)

    def classify(item):
        for index, example in enumerate(examples):
            if type(item) is type(example):
                return index
        raise AssertionError("unexpected type")

    verify(identity, classify, examples * 190)
    for first, other in ((1, True), (1, 1.0), ("x", b"x"), (b"x", "x"),
                         (1, Number(1)), ("x", Text("x")), (b"x", Blob(b"x")),
                         ("x", Opaque()), (0, Unhashable())):
        changing = (first,) * 177 + (other,) + (first,) * 846
        verify(identity, classify, changing)
        verify(changing.__getitem__, classify, tuple(range(len(changing))))
    # The two ordinary keys have already opened the table at the type switch.
    for other in (b"x", Text("x"), Opaque()):
        changing = ("x", "y") * 88 + (other,) + ("x", "y") * 240
        verify(identity, classify, changing)
        verify(changing.__getitem__, classify, tuple(range(len(changing))))
    for obj in examples[5:10]:
        trace = []

        def observed(x):
            trace.append(0)
            return x

        result = run(observed, observed, (obj,) * 200)
        assert len(trace) == 400 and all(type(x) is type(obj) for x in result)
    output = run(lambda x: x % 3, lambda x: Opaque(), tuple(range(600)))
    assert type(output) is tuple and len(output) == 600
    assert all(type(x) is Opaque for x in output)


def check_failure(items, stage, error, collapse):
    events = []

    def prepare(x):
        events.append(("prepare", x))
        if stage == "prepare" and x == -1:
            raise error
        return x % 3 if collapse and x >= 0 else x

    def finish(x):
        events.append(("finish", x))
        if stage == "finish" and x == -1:
            raise error
        return None

    try:
        run(prepare, finish, items)
    except Exception as raised:
        if type(error) is StopIteration:
            assert type(raised) is RuntimeError
        else:
            assert raised is error
    else:
        raise AssertionError("missing callback error")
    assert events[-1] == (stage, -1)
    assert events.count(("prepare", -1)) == 1
    assert ("prepare", -2) not in events
    if stage == "finish":
        assert events[-2] == ("prepare", -1)


def test_order():
    events = []

    def prepare(x):
        events.append((0, x))
        return x

    def finish(x):
        events.append((1, x))
        return x

    values = tuple(range(2053))
    assert run(prepare, finish, values) == values
    assert events == [(stage, x) for x in values for stage in (0, 1)]
    events.clear()
    assert run(lambda x: prepare(x) % 4, finish, values[:100]) == tuple(range(4)) * 25
    assert events == ([(stage, x) for x in range(4) for stage in (0, 1)]
                      + [(0, x) for x in range(4, 100)])
    for prefix in ((), (4,), (3, 4) * 86, tuple(range(450)), (7,) * 1024,
                   tuple(range(1023)), tuple(range(1030))):
        for stage in ("prepare", "finish"):
            for collapse in (False, True):
                for exc in (StopIteration, KeyError, ValueError):
                    check_failure(prefix + (-1, -2), stage, exc("stop"), collapse)
    for stage in ("prepare", "finish"):
        for case in ((-1,), (-1,) * 192, (-1,) + tuple(range(128))):
            check_failure(case, stage, StopIteration(), False)


if __name__ == "__main__":
    test_batches()
    test_reuse()
    test_types()
    test_order()
    print("All two-stage checks passed.")
