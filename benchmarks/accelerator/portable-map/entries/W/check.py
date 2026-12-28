"""Deterministic checks for the block map."""

import candidate


def answer(value):
    if type(value) is int:
        return (None, False, 0, (value, -value))[value % 4]
    if type(value) is str:
        return value.upper() + "!"
    return value[::-1]


def batch(items):
    calls = []

    def observe(value):
        calls.append(value)
        return answer(value)

    result = candidate.run(observe, items)
    reference = tuple(map(answer, items))
    assert type(result) is tuple and len(result) == len(items)
    for got, expected in zip(result, reference):
        assert type(got) is type(expected) and got == expected
    # The calls form a subsequence in input order, including every first key.
    remaining = iter(items)
    assert all(key in remaining for key in calls)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))


def forbidden(*args):
    raise AssertionError("unexpected key operation")


class UncomparableType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=UncomparableType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class Number(int):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def require_direct(items):
    calls = []

    def convert(key):
        calls.append(key)
        return False

    values = candidate.run(convert, items)
    assert type(values) is tuple and len(values) == len(items)
    assert all(value is False for value in values)
    assert len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))


def failure(items, bad, error):
    calls = []

    def convert(key):
        calls.append(key)
        if key == bad:
            raise error
        return None

    try:
        candidate.run(convert, items)
    except Exception as caught:
        if isinstance(error, StopIteration):
            assert type(caught) is RuntimeError
        else:
            assert caught is error
        assert calls[-1] == bad and calls.count(bad) == 1
    else:
        raise AssertionError("callback failure was lost")


def main():
    assert candidate.run(abs, ()) == ()
    assert candidate.run(abs, (-7, 0, 2, -7)) == (7, 0, 2, 7)
    tags = ("rack", "bay", "rack") * 100
    assert candidate.run(answer, tags) == ("RACK!", "BAY!", "RACK!") * 100
    assert candidate.run(len, tags) == (4, 3, 4) * 100

    distinct = tuple(range(-5500, 0))
    repeated = tuple(range(173)) * 38
    batch(distinct + repeated)
    batch(repeated + distinct)
    batch(distinct + repeated + distinct[::-1])
    batch(tuple(range(2048)) * 5 + (0,))
    batch((-1, -2, 1 << 450, -(1 << 450), -1) * 1800)
    batch(tuple(range(997)) * 10)
    batch(tuple((i * 71) % 659 + 659 * (i // 2048) for i in range(12500)))
    batch((5,) * 2047 + (7,) + (5,) * 2050)
    batch((1, 2, 3) * 650 + (1, 2, 4) + (1, 2, 3) * 31)
    batch(tuple("bin-" + str(i) for i in range(3000)) + tags * 23)
    batch((b"red", b"", b"blue") * 3100 + (b"new",))
    batch(("caf\u00e9", "cafE", "cafe\u0301", "") * 71)
    batch((1,) * 15)
    batch((1,) * 16)
    batch((1,) * 17)

    opaque = Opaque()
    for items in ((False, True) * 30, (0.0, -0.0) * 20, (opaque,) * 40,
                  (Number(2),) * 30, ({}, [], None) * 10,
                  (1,) * 9000 + (True,), (1,) * 200 + (Number(1),),
                  ("abc",) * 2200 + (opaque,), (b"abc",) * 2200 + ("abc",)):
        require_direct(items)

    for kind in (StopIteration, KeyError, ValueError):
        failure((11, 12, 13), 12, kind("tiny"))
        failure(tuple(range(180)), 140, kind("distinct"))
        failure((3, 4, 5) * 90, 4, kind("cycle"))
        failure((2,) * 3100, 2, kind("constant"))
        failure((3, 4) * 1024 + (3, 4, 6) * 700, 6, kind("later"))
        failure((2,) * 300 + (True,), 2, kind("mixed"))


if __name__ == "__main__":
    main()
