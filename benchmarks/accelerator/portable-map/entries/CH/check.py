"""Deterministic differential and callback-order checks for the block mapper."""

from candidate import run


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for x, y in zip(actual, expected):
            exact(x, y)
    else:
        assert actual == expected


def describe(x):
    if x == -1:
        return False
    if x == -2:
        return None
    return x % 11, x * 3


def check_plain(items, function, expect_reuse=False):
    calls = []

    def record(x):
        calls.append(x)
        return function(x)

    exact(run(record, items), tuple(map(function, items)))
    # A subsequence in input order, with each first evaluation in order.
    remaining = iter(items)
    assert all(x in remaining for x in calls)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    if expect_reuse:
        assert len(calls) < len(items)
    return calls


def forbidden(*args):
    raise AssertionError("unexpected key operation")


class StrictType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=StrictType):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


class Derived(str):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


def check_fallback(items):
    visits = []

    def visit(x):
        visits.append(x)
        return type(x) is bool

    exact(run(visit, items), tuple(type(x) is bool for x in items))
    assert len(visits) == len(items)
    assert all(x is y for x, y in zip(visits, items))


def check_exception(items, bad, error):
    visits = []

    def fail(x):
        visits.append(x)
        if x == bad:
            raise error
        return x

    try:
        run(fail, items)
    except Exception as caught:
        if type(error) is StopIteration:
            assert type(caught) is RuntimeError
        else:
            assert caught is error
    else:
        raise AssertionError("callback failure went missing")
    assert visits[-1] == bad and visits.count(bad) == 1


def main():
    exact(run(forbidden, ()), ())
    exact(run(describe, (8, -1, -2, 0, 8)), ((8, 24), False, None, (0, 0), (8, 24)))
    for length in (1, 63, 64, 95, 96, 97, 2047, 2048, 2049, 2112):
        check_plain(tuple(range(length)), describe)
    check_plain(tuple(range(95)) + (0,), describe)
    check_plain((-2,) * 2049, describe, True)
    check_plain((-1, -2, 0, 2**256, -(2**256)) * 550, describe, True)
    check_plain(("rail", "bus", "café", "bus", "") * 700, str.upper, True)
    check_plain((b"", b"east", b"west", b"north") * 1300, bytes.upper, True)

    new = tuple(range(9401))
    repeated = tuple(-1 - i % 257 for i in range(8500))
    check_plain(new + repeated, describe, True)
    check_plain(repeated + new, describe, True)
    block = tuple(range(2048))
    check_plain(block + block[::-1] + block, describe, True)
    # Successive partially overlapping working sets outgrow the table.
    groups = tuple(base + i % 1500 for base in range(0, 7000, 1300) for i in range(2048))
    check_plain(groups, describe, True)

    opaque = Opaque()
    for values in ((opaque,), (True, False), (1, True, False, 0), (0.0, -0.0),
                   ({"row": 5}, [6]), (Derived("x"),), ("x", b"x", 0)):
        check_fallback(values * 300)
    for last in (opaque, Derived("x"), b"x", {}, False):
        check_fallback(("x",) * 8300 + (last,))
    check_fallback((1,) * 8300 + (True,))

    check_exception((4,), 4, StopIteration("end"))
    check_exception(tuple(range(400)), 399, StopIteration("last"))
    check_exception((3, 4, 5) * 100, 4, StopIteration("inside"))
    check_exception((1,) * 2048 + (1, 2) * 1024, 2, KeyError("missing"))
    check_exception((7, 8, 9) * 300, 8, ValueError("bad"))

    first = check_plain((17,) * 5000, describe, True)
    second = check_plain((17,) * 5000, describe, True)
    assert first == second == [17]
    exact(run(lambda x: x + 1, (17,) * 5000), (18,) * 5000)


if __name__ == "__main__":
    main()
