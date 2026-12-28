"""Deterministic checks for ordered batch conversion and safe fallback."""

import sys

from candidate import run


def same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for left, right in zip(actual, expected):
        assert type(left) is type(right) and left == right


def mark(number):
    if number < 0:
        return None
    if number == 0:
        return False
    return number - 1


def compare(function, items):
    history = []

    def record(item):
        history.append(item)
        return function(item)

    same(run(record, items), tuple(map(function, items)))
    # Calls must form an ordered subsequence containing every distinct key.
    cursor = iter(items)
    assert all(value in cursor for value in history)
    assert tuple(dict.fromkeys(history)) == tuple(dict.fromkeys(items))


def forbidden(*args):
    raise AssertionError("input comparison, hashing or sorting")


class Meta(type):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class Hostile(metaclass=Meta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class Number(int):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class Label(str):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def fallback(items):
    calls = []

    def visit(x):
        calls.append(x)
        return type(x) is int

    same(run(visit, items), tuple(type(x) is int for x in items))
    assert len(calls) == len(items)
    assert all(x is y for x, y in zip(calls, items))


def fails(items, bad):
    for failure in (ValueError("conversion failed"), StopIteration("early end")):
        seen = []

        def transform(x):
            seen.append(x)
            if x == bad:
                raise failure
            return x

        try:
            run(transform, items)
        except Exception as exc:
            if isinstance(failure, StopIteration):
                assert type(exc) is RuntimeError
            else:
                assert exc is failure
        else:
            raise AssertionError("missing callback error")
        assert seen[-1] == bad and seen.count(bad) == 1


def main():
    same(run(mark, (3, 0, -1, 1, 3)), (2, False, None, 0, 2))
    same(run(forbidden, ()), ())
    same(run(mark, (-3, 0, 1, 8) * 256), (None, False, 0, 7) * 256)
    compare(mark, (2,) * 8193)
    compare(mark, (-1, -2, sys.hash_info.modulus, 0, -(2 ** 900)) * 300)

    distinct = tuple(range(9001))
    bursts = tuple(x for x, size in ((-1, 3), (0, 97), (9, 2100), (1, 1),
                                     (5, 513), (7, 1109), (0, 15))
                   for _ in range(size))
    compare(mark, distinct + bursts + distinct[::-1])
    compare(mark, bursts + distinct + bursts[::-1])
    compare(mark, tuple(i // 2 for i in range(11500)) + bursts)
    compare(str.upper, ("clay", "paper", "café", "paper") * 2200)
    compare(bytes.lower, tuple(str(x).encode("ascii") for x in distinct) +
            (b"Ink", b"Ink", b"WAX") * 700)

    fallback((Hostile(),) * 80)
    fallback((Number(1),) * 64)
    fallback((Label("ink"),) * 64)
    fallback((False, True) * 50)
    fallback((1.5, 3.5) * 60)
    fallback((1, 2, 3) * 3000 + (Hostile(),))
    for tail in (True, 1.0, Number(1), "one", b"one", {}, []):
        fallback((1,) * 1050 + (tail,))
    fallback((b"ink",) * 1200 + ("ink",))

    fails((1, 2, 3), 2)
    fails((7,) * 600, 7)
    fails((2, 0, 1, 3) * 200, 1)
    fails(distinct, 733)
    fails((1,) * 1024 + (3,), 3)

    calls = []

    def color(name):
        calls.append(name)
        return name.upper()

    for _ in range(2):
        calls.clear()
        same(run(color, ("red", "blue") * 1100), ("RED", "BLUE") * 1100)
        assert calls == ["red", "blue"]
    print("Passed batch, fallback, error and isolation checks")


if __name__ == "__main__":
    main()
