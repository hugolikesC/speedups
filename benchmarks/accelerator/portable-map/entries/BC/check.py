"""Check exact replies, callback order, type guards and error propagation."""

from sys import hash_info

import candidate


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for left, right in zip(actual, expected):
            exact(left, right)
    else:
        assert actual == expected


def status(value):
    return (None, False, 0, "ok", (b"flag", True))[value % 5]


def ordered(items, calls):
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    assert all(value in remaining for value in calls)


def compare(items, function):
    calls = []

    def traced(value):
        calls.append(value)
        return function(value)

    expected = tuple(function(value) for value in items)
    exact(candidate.run(traced, items), expected)
    ordered(items, calls)


def forbidden(*args):
    raise AssertionError("unsafe comparison or hashing")


class GuardedType(type):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


class Token(metaclass=GuardedType):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


class Number(int, metaclass=GuardedType):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


def expect_every_call(items):
    calls = []

    def observed(value):
        calls.append(value)
        return False

    exact(candidate.run(observed, items), (False,) * len(items))
    assert len(calls) == len(items)
    assert all(a is b for a, b in zip(items, calls))


def check_guards():
    for tail in (True, 1.0, Number(1), Token(), {}, "one", b"one"):
        expect_every_call((1,) * 2050 + (tail,))
    expect_every_call(("light",) * 128 + (b"light",))
    expect_every_call((Number(1),) * 96)
    expect_every_call((False, True) * 48)
    expect_every_call((0.0, -0.0, 1.0) * 40)
    expect_every_call((Token(), {}, [], None) * 32)
    mixed = (1, True, 1.0) * 50
    exact(candidate.run(lambda x: type(x) is bool, mixed), (False, True, False) * 50)


def check_errors():
    for items in ((-1,), (-1,) * 99, (0, 1, -1, 2) * 90,
                  tuple(range(1024)) + (5, 8, -1, 7) * 56,
                  tuple(range(127)) + (-1,)):
        for problem in (ValueError("bad cue"), StopIteration("bad cue")):
            calls = []

            def fail(value):
                calls.append(value)
                if value == -1:
                    raise problem
                return None

            try:
                candidate.run(fail, items)
            except (RuntimeError, ValueError) as caught:
                if isinstance(problem, StopIteration):
                    assert type(caught) is RuntimeError
                else:
                    assert caught is problem
            else:
                raise AssertionError("missing callback error")
            ordered(items[:items.index(-1) + 1], calls)


def main():
    exact(candidate.run(forbidden, ()), ())
    exact(candidate.run(status, (2, 1, 0, 2, 3)), (0, False, None, 0, "ok"))
    fresh = tuple(range(4800))
    repeats = (1, 3, 0, 1, 2, 4) * 920
    compare(fresh + repeats, status)
    compare(repeats + fresh, status)
    compare((4,) * 4097, status)
    collisions = (-2, -1, 0, hash_info.modulus, 2 * hash_info.modulus, 1 << 180)
    compare(collisions * 240, status)
    rotating = tuple(range(512))
    rotating = tuple(x + offset for offset in range(0, 5120, 512) for x in rotating * 2)
    compare(rotating, status)
    text = tuple("gallery " * 20 + str(i % 9) for i in range(2121))
    compare(text, lambda x: x[-1])
    compare(text, lambda x: x[-4:])
    compare(tuple(x.encode() for x in text), lambda x: x[-1])
    check_guards()
    check_errors()
    print("Exact results, order, mixed inputs and callback errors passed")


if __name__ == "__main__":
    main()
