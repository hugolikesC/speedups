"""Independent value, type, order and failure checks for two-stage mapping."""

import sys

import candidate


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    actual = candidate.run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for x, y in zip(actual, expected):
        assert type(x) is type(y) and x == y


def tray_example():
    def tray(ticket):
        return 1 + (ticket - 1) // 50

    def label(number):
        return f"Tray {number:02d}"

    tickets = (51, 100, 1, 51, 101, 1, 49, 50, 101)
    expected = ("Tray 02", "Tray 02", "Tray 01", "Tray 02", "Tray 03",
                "Tray 01", "Tray 01", "Tray 01", "Tray 03")
    assert candidate.run(tray, label, tickets) == expected
    assert candidate.run(tray, str, tickets) == ("2", "2", "1", "2", "3", "1", "1", "1", "3")
    assert candidate.run(tray, label, ()) == ()
    assert candidate.run(tray, label, (50,)) == ("Tray 01",)


def check_period(n, period):
    calls = []

    def prepare(key):
        calls.append(key)
        return key

    data = tuple(i % period for i in range(n))
    result = candidate.run(prepare, lambda v: (v, -v), data)
    assert result == tuple((v, -v) for v in data)
    assert calls == list(range(period))


def check_traffic():
    for n in (64, 65, 127, 128, 255, 256, 257):
        for period in range(1, n):
            check_period(n, period)
    for period in (1, 63, 64, 65, 911, 2049, 4033, 4095):
        check_period(4096, period)
        check_period(8193, period)

    distinct = tuple(range(12807))
    compare(str, lambda v: v.encode("ascii"), distinct)
    compare(lambda x: x, lambda x: x * 7, distinct)
    compare(lambda x: x, lambda x: (x, None), tuple(i // 87 for i in distinct))
    for project in (lambda i: i % 4096, lambda i: i // 79 % 37):
        log = []

        def finish(value):
            log.append(value)
            return (None, False, 0, "", b"")[value % 5]

        out = candidate.run(project, finish, distinct)
        assert log == list(dict.fromkeys(map(project, distinct)))
        for i, value in enumerate(out):
            correct = (None, False, 0, "", b"")[project(i) % 5]
            assert type(value) is type(correct) and value == correct

    repeated = ("shelf", "box") * 2048
    changed = repeated + repeated[:-1] + ("bin",) + repeated
    compare(lambda x: x.upper(), len, changed)
    plain = tuple(str(i) for i in range(4096))
    compare(lambda x: x, str.upper, repeated + plain + repeated)
    compare(lambda x: x, str.upper, plain + repeated + plain)
    switched = (b"box",) * 4096 + ("box",) * 4096 + (b"box",)
    compare(lambda x: x, lambda x: x + x, switched)

    m = sys.hash_info.modulus
    collisions = (-1, -2, 0, m, -m, m + 1, 1, -m + 1)
    compare(lambda x: 2 * x, str, collisions * 1100)
    compare(lambda i: collisions[i % len(collisions)], str, distinct)


def forbidden(*args):
    raise AssertionError("an ineligible value or metaclass was inspected")


class GuardMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Guard(metaclass=GuardMeta):
    __slots__ = ()
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = __repr__ = forbidden
    __bool__ = __str__ = __int__ = __bytes__ = __iter__ = forbidden


class Number(int, metaclass=GuardMeta):
    __hash__ = __eq__ = __ne__ = __repr__ = __bool__ = forbidden


class Text(str, metaclass=GuardMeta):
    __hash__ = __eq__ = __ne__ = __repr__ = __bool__ = forbidden


class Data(bytes, metaclass=GuardMeta):
    __hash__ = __eq__ = __ne__ = __repr__ = __bool__ = forbidden


class Unhashable:
    __slots__ = ()
    __hash__ = None
    __eq__ = forbidden


def check_objects():
    special = (Guard(), Number(1), Text("x"), Data(b"x"), Unhashable(), True, 1.0)
    events = []

    def prepare(value):
        events.append("p")
        return value

    def finish(value):
        events.append("f")
        return value

    items = special * 33
    results = candidate.run(prepare, finish, items)
    assert events == ["p", "f"] * len(items)
    assert type(results) is tuple and len(results) == len(items)
    assert all(type(a) is type(b) for a, b in zip(results, items))

    def tag(x):
        for i, kind in enumerate((int, str, bytes, bool, float, Guard, Number,
                                  Text, Data, Unhashable)):
            if type(x) is kind:
                return i
        raise AssertionError("unexpected input")

    mixed = ((1, b"x", "x", False) + special) * 403
    compare(lambda x: x, tag, mixed)
    compare(lambda i: mixed[i], tag, tuple(range(len(mixed))))
    for exceptional in special:
        for pos in (2048, 2052):
            compare(lambda x: x, tag, (1,) * pos + (exceptional,) + (1,) * (4095 - pos))
    output = candidate.run(lambda i: i, lambda i: Guard(), (0, 1) * 4096 + (0,))
    assert len(output) == 8193 and all(type(v) is Guard for v in output)


def check_order():
    calls = []

    def prepare(i):
        calls.append(("p", i))
        return i // 10

    def finish(j):
        calls.append(("f", j))
        return j * 2

    result = candidate.run(prepare, finish, (10, 11, 10, 22, 23, 22, 10, 30))
    assert result == (2, 2, 2, 4, 4, 4, 2, 6)
    assert calls == [("p", 10), ("f", 1), ("p", 11), ("p", 22),
                     ("f", 2), ("p", 23), ("p", 30), ("f", 3)]


def check_failure(items, stage, error):
    calls = []

    def record(phase, value):
        calls.append((phase, value))
        if phase == stage and value == 2:
            raise error("callback failure")
        assert value < 3, "advanced beyond the failing record"
        return value

    try:
        candidate.run(lambda x: record("p", x), lambda x: record("f", x), items)
    except Exception as exc:
        assert type(exc) is (RuntimeError if error is StopIteration else error)
        if error is not StopIteration:
            assert exc.args == ("callback failure",)
    else:
        raise AssertionError("missing callback error")
    assert calls[-1] == (stage, 2) and calls.count((stage, 2)) == 1
    if items[0] == 0:
        assert calls[:4] == [("p", 0), ("f", 0), ("p", 1), ("f", 1)]


def main():
    tray_example()
    check_traffic()
    check_objects()
    check_order()
    for items in ((2,), (0, 1, 2, 3), (0, 1, 2, 3) * 100, tuple(range(4096)),
                  (0, 1) * 2048 + (0, 1, 2, 3) * 1024, tuple(range(-4096, 80))):
        for stage in ("p", "f"):
            for error in (StopIteration, KeyError, ValueError, TypeError):
                check_failure(items, stage, error)


if __name__ == "__main__":
    main()
