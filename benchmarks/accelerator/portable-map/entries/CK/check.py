"""Check answers, first encounters, unsafe key types and exceptional callbacks."""

from collections import Counter

from candidate import run


def value(x):
    if type(x) is str:
        return x.upper()
    if type(x) is bytes:
        return x[::-1]
    if x == 0:
        return None
    if x == 1:
        return False
    return x * 2


def check(items):
    calls = []

    def record(item):
        calls.append(item)
        return value(item)

    actual = run(record, items)
    expected = tuple(map(value, items))
    assert type(actual) is tuple and actual == expected
    assert all(type(a) is type(b) for a, b in zip(actual, expected))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    assert Counter(calls) <= Counter(items)
    return calls


def forbidden(*args):
    raise AssertionError("an unsafe key or type was inspected")


class Meta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Trap(metaclass=Meta):
    __eq__ = __ne__ = __hash__ = __lt__ = __bool__ = forbidden


class Number(int):
    __eq__ = __ne__ = __hash__ = __lt__ = forbidden


def check_plain(items):
    calls = []

    def convert(item):
        calls.append(item)
        return type(item) is int

    result = run(convert, items)
    assert type(result) is tuple and len(result) == len(items) == len(calls)
    assert all(a is b for a, b in zip(items, calls))
    assert all(flag is (type(x) is int) for flag, x in zip(result, items))


def check_errors(items, bad):
    for failure in (StopIteration(), KeyError("bad key"), ValueError("bad value")):
        calls = []

        def callback(x):
            calls.append(x)
            if x == bad:
                raise failure
            return x

        try:
            run(callback, items)
        except RuntimeError:
            assert type(failure) is StopIteration
        except (ValueError, KeyError) as error:
            assert error is failure
        else:
            raise AssertionError("callback error lost")
        assert calls[-1] == bad and calls.count(bad) == 1


def main():
    assert run(value, ()) == ()
    assert run(value, (2, 0, 1, -7)) == (4, None, False, -14)
    assert run(value, ("a", "box", "a")) == ("A", "BOX", "A")
    check(())
    check((b"west",))
    check((b"west", b"east", b"north") * 3100)
    check(("row", "shelf", "row", "box") * 2200)
    check(("one",) * 9001)
    # Equal hashes of unequal integers must still select distinct replies.
    check((-1, -2, 1, 0, 2 ** 120, -(2 ** 120)) * 35)

    fresh = tuple(range(4096))
    hot = (0, 1, 2, 3) * 1024
    cold = tuple(range(5000, 9096))
    assert check(fresh + fresh[::-1] + hot) == list(fresh)
    assert check(hot + hot + hot[:311] + cold) == [0, 1, 2, 3, *cold]
    check(fresh + cold + hot + cold + hot + fresh)
    check(hot + hot[:4045] + (4, 5) * 2200 + fresh + hot)
    check(fresh + fresh[1:] + (8192,) + fresh[::-1])
    check(tuple(str(x) for x in fresh + hot + cold + hot))

    trap = Trap()
    for other in (True, 1.0, "1", b"1", {}, [], Number(1), trap):
        check_plain(hot * 3 + (other,))
    check_plain((trap,) * 20)
    check_plain((Number(4),) * 20)
    check_plain((True, False) * 10)
    check_plain((1.5, 2.5) * 10)
    check_plain(("label", b"label") * 8)

    check_errors((0, 1, 2), 1)
    check_errors((9,) * 50, 9)
    check_errors(hot, 2)
    check_errors(fresh, 21)
    check_errors(fresh + cold, 5001)
    check_errors(hot + hot[:311] + cold, 5003)
    check_errors(hot + hot + (1, 6, 0, 7), 6)
    check_errors((1, True) * 10 + (9, 7), 9)
    assert run(lambda x: x + 1, hot) == (1, 2, 3, 4) * 1024
    assert run(lambda x: x - 1, hot) == (-1, 0, 1, 2) * 1024
    assert check(hot) == check(hot) == [0, 1, 2, 3]
    print("PASS exact outputs, changes in both directions, type gate and failures")


if __name__ == "__main__":
    main()
