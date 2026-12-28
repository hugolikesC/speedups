"""Checks for type gates, block boundaries, reuse and callback failures."""

from collections import Counter

import candidate


def forbidden(*args):
    raise AssertionError("unexpected comparison or hashing")


class HostileMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Hostile(metaclass=HostileMeta):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


class Number(int, metaclass=HostileMeta):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


class Text(str, metaclass=HostileMeta):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


def unchanged_order(items):
    calls = []

    def tag(item):
        calls.append(item)
        return type(item).__name__

    result = candidate.run(tag, items)
    assert type(result) is tuple
    assert result == tuple(type(x).__name__ for x in items)
    assert len(calls) == len(items)
    assert all(x is y for x, y in zip(calls, items))


def convert(x):
    if type(x) is int:
        if x == -1:
            return None
        if x == -2:
            return False
        return 3 * x - 1
    return x[::-1]


def verify(items):
    calls = []

    def invoke(x):
        calls.append(x)
        return convert(x)

    expected = tuple(map(convert, items))
    result = candidate.run(invoke, items)
    assert type(result) is tuple and len(result) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(result, expected))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    assert not (Counter(calls) - Counter(items))


def boundaries():
    assert candidate.run(abs, ()) == ()
    assert candidate.run(abs, (-6, 3, -6, 0)) == (6, 3, 6, 0)
    for n in (1, 47, 48, 49, 511, 512, 513, 1023, 1024, 1025):
        verify(tuple(i % 7 - 2 for i in range(n)))
    head = tuple(range(3000))
    cycle = (-1, -2, 0, 10**90, -(10**91), 8, 3) * 1103
    tail = tuple(range(8000, 9000))
    verify(head + cycle + tail)
    verify((head + cycle + tail)[::-1])
    verify(cycle[:511] + (405,) + cycle[512:])
    verify(("long common prefix" * 12 + "!", "other", "") * 560)
    verify(tuple(("shelf-" + str(i % 101)) for i in range(3200)))
    verify((b"a", b"b", b"\x00", b"\xff") * 480 + (b"z",))
    verify(tuple(str(i % 45).encode("ascii") for i in range(9201)))
    # Many unrelated working sets, followed by another visit to an old one.
    pages = tuple(start + i % 352 for start in range(0, 19000, 1000)
                  for i in range(512))
    verify(pages + pages[:512])
    row = tuple(range(512))
    verify(row + row + row[:43])
    verify(row + row[490:] + row[:490] + row)
    verify(((-1, -2) * 256 + (0,)) * 5)


def mixed():
    for items in (
        (True, False) * 100,
        (1.0, 1.0, 2.5) * 70,
        (1, 1.0, True, 0, -0.0, False) * 70,
        (b"x", "x") * 400,
        ({"k": 3}, [1, 2], Hostile()) * 60,
        (Hostile(),) * 1024,
        (Number(5),) * 512,
        (5,) * 8192 + (Number(5),),
        ("trail",) * 1500 + (Text("trail"),),
        (b"entry",) * 1024 + (Hostile(),),
        (17,) * 600 + ({"k": 3},),
    ):
        unchanged_order(items)


def errors():
    # A short direct batch, distinct keys, repeat-heavy keys and a late miss.
    for items in ((1, 2, 910), tuple(range(1000)),
                  (-1, -2) * 240 + (910,) + (3,) * 31,
                  (-1, -2) * 240 + (4,) * 32 + (-1, -2) * 253 + (910, 2)):
        for problem in (StopIteration(), KeyError("callback"), ValueError("bad input")):
            calls = []

            def fail(x):
                calls.append(x)
                if x == 910:
                    raise problem
                return x

            try:
                candidate.run(fail, items)
            except Exception as caught:
                if type(problem) is StopIteration:
                    assert type(caught) is RuntimeError
                else:
                    assert caught is problem
            else:
                raise AssertionError("callback failure was lost")
            assert calls[-1] == 910 and calls.count(910) == 1


def isolated():
    items = (2, 3) * 400 + (7,)
    calls = []

    def f(x):
        calls.append(x)
        return x + 8

    first = candidate.run(f, items)
    calls.clear()
    second = candidate.run(f, items)
    assert first == second == tuple(x + 8 for x in items)
    assert set(calls) == {2, 3, 7}
    assert candidate.run(lambda x: None, items) == (None,) * len(items)
    assert all(x is False for x in candidate.run(lambda x: False, items))


if __name__ == "__main__":
    boundaries()
    mixed()
    errors()
    isolated()
    print("Portable map checks passed.")
