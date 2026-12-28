"""Differential and observable-order checks for bounded batch reuse."""

from collections import Counter
from sys import hash_info

from candidate import run


def transform(x):
    if type(x) is int:
        if x == 0:
            return None
        if x == 1:
            return False
        if x == 2:
            return 0
        return 2 * x - 3
    return x[::-1] + x[:1]


def verify(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b


def compare(items):
    calls = []

    def record(x):
        calls.append(x)
        return transform(x)

    verify(run(record, items), tuple(map(transform, items)))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    assert Counter(calls) <= Counter(items)


def forbidden(*args):
    raise AssertionError("compared or hashed an unsupported input")


class TrapMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Trap(metaclass=TrapMeta):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


class SpecialInt(int):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


def fallback(items):
    seen = []

    def record(x):
        seen.append(x)
        return type(x).__name__

    verify(run(record, items), tuple(type(x).__name__ for x in items))
    assert len(seen) == len(items)
    assert all(a is b for a, b in zip(seen, items))


def errors(items, key):
    for failure in (StopIteration(), KeyError("missing"), ValueError("bad")):
        seen = []

        def record(x):
            seen.append(x)
            if x == key:
                raise failure
            return x

        try:
            run(record, items)
        except Exception as exc:
            if type(failure) is StopIteration:
                assert type(exc) is RuntimeError
            else:
                assert exc is failure
        else:
            raise AssertionError("callback failure was lost")
        assert seen[-1] == key and seen.count(key) == 1


def main():
    verify(run(transform, (1, 0, -5, 2, 1)), (False, None, -13, 0, False))
    compare(())
    compare((1,))
    for size in (47, 48, 511, 512, 1023, 1024, 1025, 8193):
        compare((0,) * size)
        compare(tuple(i % 4 for i in range(size)))

    changing = tuple(range(100, 6244))
    bursts = tuple(i % 7 for i in range(90)
                   for _ in range(1 + 43 * (i % 11)))
    compare(changing + bursts)
    compare(bursts + changing)
    compare(tuple(i // 2 for i in range(12288)))
    compare(tuple(i * hash_info.modulus for i in range(-9, 10)) * 110)
    compare(tuple("shelf " + str(i % 35) for i in range(2500)))
    compare(tuple(bytes([i % 17]) for i in range(2561)))
    compare((b"", b"blue", b"blue", b"") * 350 + (b"green",))
    compare((1, 2) * 512 + (1, 2, 3, 0) * 256 + (1, 2) * 512)

    fallback((True, False) * 60)
    fallback((1,) * 4096 + (True,))
    fallback((4.0,) * 80)
    fallback(({}, [], Trap(), 1, True, "1", b"1") * 16)
    fallback((Trap(),) * 100)
    fallback((SpecialInt(3),) * 80)
    fallback((3,) * 2048 + (SpecialInt(3),))
    fallback(("a",) * 8192 + (Trap(),))
    fallback(("a", b"a") * 100)
    errors((4, 5, 6), 5)
    errors(changing, 112)
    errors((5,) * 3000, 5)
    errors((4, 5) * 512 + (4, 6, 5) * 160, 6)
    errors((True, False) * 100, False)

    repeated = (2, 3) * 70
    verify(run(lambda x: x + 1, repeated), (3, 4) * 70)
    verify(run(lambda x: x - 1, repeated), (1, 2) * 70)
    print("Portable map checks passed.")


if __name__ == "__main__":
    main()
