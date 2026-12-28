"""Correctness checks for run. Call traces are local to the checks."""

from candidate import run


def tags(x):
    return (None, False, 0, -x, ("shelf", x))[x % 5]


def check_map(items, fn):
    calls = []

    def record(x):
        calls.append(x)
        return fn(x)

    answer = run(record, items)
    expected = tuple(map(fn, items))
    assert type(answer) is tuple and len(answer) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(answer, expected))
    # Calls follow a subsequence of positions with the same first occurrences.
    remaining = iter(items)
    assert all(x in remaining for x in calls)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    return calls


def forbidden(*args):
    raise AssertionError("unexpected key operation")


class Meta(type):
    __eq__ = __hash__ = forbidden


class Hostile(metaclass=Meta):
    __slots__ = ()
    __bool__ = __eq__ = __ne__ = __lt__ = __hash__ = forbidden


class SpecialInt(int):
    __eq__ = __hash__ = forbidden


class SpecialText(str):
    __eq__ = __hash__ = forbidden


class SpecialBytes(bytes):
    __eq__ = __hash__ = forbidden


def fallback(items):
    calls = []

    def visit(x):
        calls.append(x)
        return False if type(x) is bool else None

    answer = run(visit, items)
    assert type(answer) is tuple and len(answer) == len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))
    assert all(y is (False if type(x) is bool else None) for x, y in zip(items, answer))


def error_case(items, bad, error):
    calls = []

    def visit(x):
        calls.append(x)
        if x == bad:
            raise error
        return False

    try:
        run(visit, items)
    except Exception as caught:
        if isinstance(error, StopIteration):
            assert type(caught) is RuntimeError
        else:
            assert caught is error
        assert calls[-1] == bad and calls.count(bad) == 1
    else:
        raise AssertionError("lost callback exception")


def main():
    assert run(lambda x: x // 3, (11, -8, 11, 0)) == (3, -3, 3, 0)
    assert run(forbidden, ()) == ()
    assert run(lambda x: "done", ("blue",)) == ("done",)
    cases = (-2, -1, 0, 1, 2, (1 << 61) - 1, 1 << 210, -(1 << 197))
    for n in (23, 24, 25, 1023, 1024, 2047, 2048, 2049):
        check_map(tuple(cases[i % len(cases)] for i in range(n)), tags)
    check_map(tuple("zone %d" % (i % 37) for i in range(4099)), str.upper)
    check_map(tuple(bytes((i % 19, 0, 255)) for i in range(4193)), bytes.hex)

    # Cold to hot, hot to cold, and a return to the old working set.
    scan = tuple(range(10000, 16144))
    hot = tuple(i % 17 for i in range(4096))
    assert len(check_map(scan + hot, tags)) == len(scan) + 17
    assert len(check_map(hot + scan + hot, tags)) == len(scan) + 17
    # Odd periods, two-block replay, changes of working set and partial hits.
    for period in (997, 1601, 4051, 4096, 4097):
        check_map(tuple(i % period for i in range(10285)), tags)
    blocks = tuple(start + i % 1200
                   for start in (0, 1200, 2400, 3400, 5500, 6700, 0)
                   for i in range(2048))
    check_map(blocks, tags)
    check_map((5,) * 2048 + (5, 8, 9, 5) * 512, tags)

    for other in ((True, False), (0.0, -0.0, 1.0), (Hostile(),),
                  (SpecialInt(1),), (SpecialText("a"),), (SpecialBytes(b"a"),),
                  ({}, [], Hostile()), (1, True, 1.0, "x", b"x")):
        fallback(other * 40)
        fallback((1,) * 8193 + other)
    fallback(("a",) * 4096 + (SpecialText("a"),))
    fallback((b"a",) * 4096 + (SpecialBytes(b"a"),))

    for data, bad in (((1, 2, 3), 2), ((1, 2, 3), 3), (tuple(range(1024)), 900),
                      ((7,) * 2048 + (7, 8, 9) * 500, 8), ((7, 8, 9) * 90, 9)):
        error_case(data, bad, StopIteration("end"))
        error_case(data, bad, KeyError("sample"))
        error_case(data, bad, ValueError("sample"))
    marker = Hostile()
    assert all(y is marker for y in run(lambda x: marker, (2, 3) * 90))
    assert run(lambda x: None, (3,) * 80) == (None,) * 80
    assert run(lambda x: "fresh", (3,) * 80) == ("fresh",) * 80


if __name__ == "__main__":
    main()
