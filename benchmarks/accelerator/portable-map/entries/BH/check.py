"""Deterministic differential, ordering and exception checks."""

from sys import hash_info

from candidate import run


def typed(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for result, wanted in zip(actual, expected):
        assert type(result) is type(wanted) and result == wanted


def compare(items, function):
    called = []

    def trace(value):
        called.append(value)
        return function(value)

    typed(run(trace, items), tuple(map(function, items)))
    assert tuple(dict.fromkeys(called)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    for value in called:
        assert any(original == value for original in remaining)
    return called


def forbidden(*args):
    raise AssertionError("unexpected key operation")


class Guard(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Hostile(metaclass=Guard):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = __bool__ = forbidden


class Number(int, metaclass=Guard):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


def once_per_position(items):
    calls = []

    def record(x):
        calls.append(x)
        return False

    typed(run(record, items), (False,) * len(items))
    assert len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))


def check_error(items, bad, error):
    calls = []

    def convert(x):
        calls.append(x)
        if x == bad:
            raise error
        return x

    try:
        run(convert, items)
    except Exception as caught:
        if isinstance(error, StopIteration):
            assert type(caught) is RuntimeError
        else:
            assert caught is error
    else:
        raise AssertionError("missing exception")
    assert calls[-1] == bad and calls.count(bad) == 1


def main():
    typed(run(lambda x: x * x, ()), ())
    typed(run(lambda x: x * x, (3, -4, 3)), (9, 16, 9))
    typed(run(bytes.upper, (b"ab", b"Ab", b"x")), (b"AB", b"AB", b"X"))
    for n in (1, 63, 64, 65, 1023, 1024, 1025, 9001):
        compare(("amber",) * n, str.upper)
        compare(tuple(i % 7 for i in range(n)), lambda x: (None, False, 0)[x % 3])

    cold = tuple(b"print-%05d" % i for i in range(5100))
    hot = tuple(b"TAG-%02d" % (i % 9) for i in range(5200))
    for job in (cold + hot, hot + cold, hot[::-1] + cold + hot):
        assert len(compare(job, bytes.lower)) < len(job)
    compare(("red", "green", "blue") * 3100, str.upper)
    compare((b"front",) * 777 + (b"back",) + (b"front",) * 246, bytes.upper)

    palette = (1, 2) * 512
    changed = (1,) * 900 + (3,) + (2,) * 123
    compare(palette + changed + palette + palette + (1, 2), lambda x: x - 6)
    blocks = tuple((j,) * 424 + tuple(range(j, j + 600))
                   for j in range(0, 6000, 1000))
    compare(sum(blocks, ()) + blocks[0], lambda x: x // 5)
    collisions = (-2, -1, 0, hash_info.modulus, -hash_info.modulus, 1 << 2000)
    compare(collisions * 400, lambda x: x + 1)

    for odd in (True, 1.0, "1", b"1", {}, Hostile(), Number(1)):
        once_per_position((1,) * 5000 + (odd,) + (1,) * 5000)
    for odd in (True, 1.0, {}, Hostile(), Number(1)):
        once_per_position((odd,) * 100)
    once_per_position((b"one", "one", 1, True, Number(1), Hostile(), {}) * 300)

    for error in (StopIteration, KeyError, ValueError):
        check_error((1, 2, 3), 2, error("tiny"))
        check_error(tuple(range(500)), 271, error("distinct"))
        check_error(palette, 2, error("small dictionary"))
        check_error((4,) * 5000, 4, error("uniform"))
        check_error(palette + changed, 3, error("lookup miss"))
        check_error((1,) * 77 + (2.0, 3), 2.0, error("mixed"))

    def twice(x):
        return 2 * x

    compare(palette, twice)
    compare(palette, twice)
    compare(palette, lambda x: x + 8)
    print("All portable map checks passed.")


if __name__ == "__main__":
    main()
