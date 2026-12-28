"""Compare values, exact types, callback order and exception behavior."""

from candidate import run


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for value, target in zip(actual, expected):
            same(value, target)
    else:
        assert actual == expected


def compare(function, items):
    expected = tuple(map(function, items))
    calls = []

    def observed(x):
        calls.append(x)
        return function(x)

    same(run(observed, items), expected)
    # Each evaluation must correspond to a position in increasing order.
    remaining = iter(items)
    assert all(key in remaining for key in calls)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))


def forbidden(*args):
    raise AssertionError("unexpected operation on a fallback key")


class TrapMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Trap(metaclass=TrapMeta):
    __eq__ = __ne__ = __lt__ = __hash__ = __bool__ = __len__ = forbidden


class Integer(int):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


class Text(str):
    __eq__ = __ne__ = __lt__ = __hash__ = __len__ = forbidden


def fallback(items):
    calls = []

    def record(x):
        calls.append(x)
        return None

    same(run(record, items), (None,) * len(items))
    assert len(calls) == len(items)
    assert all(a is b for a, b in zip(items, calls))


def fallbacks():
    trap = Trap()
    fallback((trap,) * 100)
    fallback((1,) * 9000 + (trap,))
    fallback((Integer(3),) * 80)
    fallback(("same",) * 2048 + (Text("same"),))
    fallback((True, False) * 33)
    fallback((1, 0) * 40 + (True,))
    fallback((0.0, -0.0, 1.0, float("nan")) * 20)
    fallback((b"note",) * 1024 + ("note",))
    fallback(({"v": 4}, [], "note", trap) * 11)


def errors():
    for items in ((0, 1, 2), (0, 1, 2) * 320, tuple(range(140)),
                  (0, 1) * 256 + (0, 2, 1) * 128):
        for error in (KeyError(2), ValueError(2), StopIteration(2)):
            calls = []

            def fail(x):
                calls.append(x)
                if x == 2:
                    raise error
                return False

            try:
                run(fail, items)
            except Exception as exc:
                if type(error) is StopIteration:
                    assert type(exc) is RuntimeError
                else:
                    assert exc is error
            else:
                raise AssertionError("callback failure was swallowed")
            assert calls[-1] == 2 and calls.count(2) == 1


def integer_value(x):
    return (None, False, 0, True, -x)[x % 5]


def describe(x):
    return len(x), x[:3], x[-2:]


def traffic():
    for size in (1, 31, 32, 65, 511, 512, 513):
        compare(integer_value, tuple(i % 7 for i in range(size)))
    collisions = tuple((i % 19 - 9) * (2**61 - 1) for i in range(1400))
    compare(integer_value, collisions)
    # Repeated zeros mixed with fresh keys fill and retire the dictionary.
    churn = tuple(b * 512 + i if i % 5 else 0
                  for b in range(20) for i in range(512))
    compare(integer_value, churn)
    cold = tuple(f"line {i}" for i in range(3072))
    hot = tuple("part " * 60 + str((i // 11) % 7) if i % 5 else f"row {i}"
                for i in range(3072))
    cycle = tuple("café " + str(i % 13) for i in range(3101))
    compare(describe, cold + hot + cycle)
    compare(describe, cycle + hot + cold)
    compare(describe, tuple(s.encode() for s in cold + cycle + hot))
    compare(describe, cold[:512] * 3 + ("",) * 900)
    compare(describe, (b"", b"a", b"ab") * 543)


def isolated():
    calls = []

    def record(x):
        calls.append(x)
        return x * x

    rows = (3, -4) * 400
    expected = (9, 16) * 400
    for _ in range(2):
        calls.clear()
        same(run(record, rows), expected)
        assert calls == [3, -4]


def late_text():
    # A long footer repeats among short labels only in the second half.
    footer = "appendix " * 100
    rows = tuple(footer if i >= 1024 and i % 256 == 255 else str(i)
                 for i in range(2048))
    seen = []

    def width(x):
        if x == footer:
            seen.append(x)
        return len(x)

    same(run(width, rows), tuple(map(len, rows)))
    assert seen == [footer]


if __name__ == "__main__":
    same(run(abs, ()), ())
    same(run(abs, (-4, 2, -4, 0)), (4, 2, 4, 0))
    fallbacks()
    traffic()
    errors()
    isolated()
    late_text()
