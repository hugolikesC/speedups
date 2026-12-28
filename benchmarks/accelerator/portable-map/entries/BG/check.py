"""Differential and call-order checks for the first-batch mapper."""

from sys import hash_info

import candidate


def project(x):
    if type(x) is bytes:
        code = sum(x)
    elif type(x) is str:
        code = sum(map(ord, x))
    else:
        code = x
    if code % 7 == 0:
        return None
    if code % 7 == 1:
        return False
    if code % 7 == 2:
        return 0
    return (x, code)


def compare(keys):
    calls = []

    def apply(x):
        calls.append(x)
        return project(x)

    expected = tuple(map(project, keys))
    actual = candidate.run(apply, keys)
    assert type(actual) is tuple and len(actual) == len(keys)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(keys))
    positions = iter(keys)
    assert all(key in positions for key in calls)


def forbidden(*args):
    raise AssertionError("unsupported key inspected")


class Meta(type):
    __eq__ = __hash__ = forbidden


class Hostile(metaclass=Meta):
    __eq__ = __lt__ = __hash__ = __bool__ = forbidden


class Text(str):
    __eq__ = __lt__ = __hash__ = forbidden


class Quantity(int):
    __eq__ = __lt__ = __hash__ = forbidden


def fallback(keys):
    calls = []

    def capture(x):
        calls.append(x)
        return type(x) is int

    actual = candidate.run(capture, keys)
    assert type(actual) is tuple and len(actual) == len(keys) == len(calls)
    assert all(x is y for x, y in zip(keys, calls))
    assert all(v is (type(x) is int) for v, x in zip(actual, keys))


def errors(keys):
    for exception in (StopIteration, ValueError, KeyError):
        calls = []

        def fail(x):
            calls.append(x)
            if x == -1:
                raise exception("failed")
            return None

        try:
            candidate.run(fail, keys)
        except Exception as error:
            assert type(error) is (RuntimeError if exception is StopIteration else exception)
            assert calls[-1] == -1
        else:
            raise AssertionError("callback failure was swallowed")


def main():
    assert candidate.run(str.upper, ("red", "blue", "red")) == ("RED", "BLUE", "RED")
    compare(())
    compare((3,))
    for n in (15, 16, 31, 32, 33, 1023, 1024, 1025, 2049):
        compare((b"",) * n)
        compare(tuple(i % 11 for i in range(n)))
    period = tuple(bytes((i,)) for i in range(256))
    compare(period * 34 + period[:17])
    compare((b"x", b"xy", b"x", b"z") * 530 + (b"extra",))
    compare(tuple(f"line-{i}" for i in range(1024)) * 3)
    unique = tuple(range(5600))
    repeated = (4, -2, 4, 1, 2, 0, 3) * 650
    compare(unique + repeated)
    compare(repeated + unique)
    compare(tuple(i * hash_info.modulus for i in range(-25, 25)) * 8)
    compare(tuple(j * 511 + i % 511 for j in range(9) for i in range(1024)))
    compare(tuple(str(700 * j + i % 700) for j in range(7) for i in range(1024)))
    compare((1, 2) * 512 + (1, 2) * 510 + (1, 3, 4, 5) + (3,))
    fallback((Hostile(),) * 40)
    fallback(("a",) * 9000 + (Text("a"),))
    fallback((1,) * 64 + (Quantity(1),))
    fallback((1,) * 1024 + (True, False))
    fallback((True, False) * 50)
    fallback((1.0, 0.0, -0.0) * 40)
    fallback((b"x",) * 80 + ("x", {}, [], Hostile()))
    errors((2, -1, 4))
    errors(tuple(range(64)) + (-1, 80))
    errors((0, 1, -1, 3) * 17)
    errors((1, 2) * 512 + (1, -1, 2, 3) * 64)
    keys = (0, 1) * 64
    assert candidate.run(lambda x: x + 5, keys) == (5, 6) * 64
    assert candidate.run(lambda x: x - 3, keys) == (-3, -2) * 64


if __name__ == "__main__":
    main()
