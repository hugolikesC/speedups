"""Exact result, ordering, mixed-input and error checks."""

import candidate


def forbidden(*args):
    raise AssertionError("unsafe operation on an input or its type")


class TrapType(type):
    __eq__ = __ne__ = __hash__ = __lt__ = forbidden


class Trap(metaclass=TrapType):
    __eq__ = __ne__ = __hash__ = __lt__ = __bool__ = forbidden


class SubInt(int, metaclass=TrapType):
    __eq__ = __ne__ = __hash__ = __lt__ = forbidden


class SubText(str):
    __eq__ = __ne__ = __hash__ = __lt__ = forbidden


class SubBytes(bytes):
    __eq__ = __ne__ = __hash__ = __lt__ = forbidden


def check_direct(items):
    seen = []

    def observe(x):
        seen.append(x)
        return type(x) is int

    result = candidate.run(observe, items)
    assert type(result) is tuple and len(result) == len(items) == len(seen)
    assert all(x is y for x, y in zip(items, seen))
    assert all(y is (type(x) is int) for x, y in zip(items, result))


def check_values(fn, items):
    calls = []

    def observe(x):
        calls.append(x)
        return fn(x)

    expected = tuple(map(fn, items))
    result = candidate.run(observe, items)
    assert type(result) is tuple and len(result) == len(expected)
    assert all(type(x) is type(y) and x == y for x, y in zip(result, expected))
    # Calls are a subsequence and introduce new keys in input order.
    positions = iter(items)
    assert all(x in positions for x in calls)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    return calls


def classify(n):
    return (None, False, 0, True, 1, n, -n)[n % 7]


def check_errors(items, bad):
    for raised, expected in ((KeyError, KeyError), (ValueError, ValueError),
                              (StopIteration, RuntimeError)):
        seen = []

        def convert(x):
            seen.append(x)
            if x == bad:
                raise raised("stop here")
            return x

        try:
            candidate.run(convert, items)
        except expected:
            assert seen[-1] == bad and seen.count(bad) == 1
        else:
            raise AssertionError("lost a callback error")


def main():
    square = lambda x: x * x - 2
    assert candidate.run(square, ()) == ()
    assert candidate.run(square, (-2, 0, 3, -2)) == (2, -2, 7, 2)
    assert candidate.run(str, (42,)) == ("42",)

    for bad in (True, 1.0, {}, Trap(), SubInt(1), SubText("a"), SubBytes(b"a")):
        check_direct((bad,) * 35)
        check_direct((1,) * 8700 + (bad,))
    check_direct((1, 1.0, True, False, None, [], {}, Trap()) * 20)
    check_direct(("a",) * 256 + (b"a",))
    check_direct((b"a",) * 256 + (SubBytes(b"a"),))
    check_direct(("a",) * 256 + (SubText("a"),))

    fresh = tuple(range(5120))
    dense = tuple(9000 + i % 13 for i in range(5120))
    for items in (fresh + dense, dense + fresh):
        assert len(check_values(classify, items)) < len(items)
    check_values(classify, (-1, -2, 1 << 230, -(1 << 230), 0, 1) * 900)
    check_values(classify, tuple(range(7)) * 300 + tuple(range(3, 10)) * 400)
    check_values(str.upper, tuple("shelf " + str(i % 17) for i in range(6000)))
    check_values(bytes.lower, tuple(bytes((65 + i % 19,)) for i in range(4200)))
    long_rows = tuple("aisle " + "7".zfill(400) for _ in range(100))
    assert check_values(len, long_rows) == [long_rows[0]]
    check_values(abs, tuple(range(-2048, 0)) * 3)
    assert check_values(classify, (7,) * 128) == [7]
    assert check_values(classify, (7,) * 128) == [7]
    assert candidate.run(str, (7,) * 128) == ("7",) * 128

    check_errors((0, 1, 2), 1)
    check_errors((2,) * 50, 2)
    check_errors(tuple(range(2000)), 1700)
    check_errors((1, 2, 3) * 100, 2)
    check_errors((1, 2) * 1024 + (2, 0, 3, 2) * 512, 3)


if __name__ == "__main__":
    main()
