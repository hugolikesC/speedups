"""Deterministic checks for exact values, call order and failure paths."""

from sys import hash_info

from candidate import run


def equal(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for left, right in zip(actual, expected):
        assert type(left) is type(right) and left == right


def paint(number):
    return (None, False, 0, "white", b"black")[number % 5]


def check_values(items, function):
    calls = []

    def observe(item):
        calls.append(item)
        return function(item)

    equal(run(observe, items), tuple(map(function, items)))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    stream = iter(items)
    assert all(any(value == arg for value in stream) for arg in calls)
    return calls


def changing():
    fresh = tuple(range(10000, 10000 + 4097 * 3))
    cycle = tuple(i % 173 for i in range(4097 * 3))
    for items in (fresh + cycle, cycle + fresh, fresh + cycle + fresh, cycle + fresh + cycle):
        calls = check_values(items, paint)
        assert sum(x < 173 for x in calls) == 173
    for period in (1, 63, 64, 65, 233, 1025, 4095, 4096):
        items = tuple(i % period for i in range(4097 * 3 + 13))
        assert len(check_values(items, paint)) == period
    modulus = hash_info.modulus
    check_values((-1, -2, 0, modulus, 2 * modulus, -modulus) * 300, paint)
    check_values(fresh + fresh, paint)


def forbidden(*args):
    raise AssertionError("unexpected input or type operation")


class Meta(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Opaque(metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = __bool__ = forbidden


class Tagged(int):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


class Callable:
    __getattribute__ = forbidden

    def __call__(self, x):
        return x + 1


def fallback():
    obj = Opaque()
    for fragment in ((True,), (0.0, -0.0), ({},), (obj,), (Tagged(1),),
                     (1, True), ("1", 1, b"1"), (obj, {}, Tagged(2))):
        for items in (fragment * 80, (1,) * 9000 + fragment, fragment + (1,) * 9000):
            calls = []

            def classify(x):
                calls.append(x)
                return type(x) is int

            equal(run(classify, items), tuple(type(x) is int for x in items))
            assert len(calls) == len(items)
            assert all(a is b for a, b in zip(calls, items))


def failures():
    unique = tuple(range(4097))
    repeated = (20, 21) * 2048 + (20,)
    broken = (-1, -2) * 2048 + (-1,)
    for items in ((-1, 0), (-1,) * 70, broken, broken + unique,
                  unique + broken, repeated + (-1,) + unique,
                  (-1,) + unique[1:] + repeated, (True,) * 80 + (-1, 0)):
        for error in (StopIteration, ValueError, KeyError):
            calls = []

            def convert(x):
                calls.append(x)
                if x == -1:
                    raise error("broken")
                return x

            try:
                run(convert, items)
            except Exception as exc:
                assert type(exc) is (RuntimeError if error is StopIteration else error)
                assert calls[-1] == -1 and calls.count(-1) == 1
            else:
                raise AssertionError("missing callback error")


def main():
    equal(run(forbidden, ()), ())
    equal(run(paint, (3, 1, 2, 0, 4, 3)), ("white", False, 0, None, b"black", "white"))
    words = tuple("tile-%d" % (i % 87) for i in range(12031))
    check_values(words, str.upper)
    check_values(tuple(s.encode("ascii") for s in words), bytes.upper)
    check_values((b"blue",) * 9000, bytes.lower)
    check_values(tuple(range(37)) * 100, Callable())
    for offset in (1, 100):
        equal(run(lambda x: x + offset, (0, 1) * 300), (offset, offset + 1) * 300)
    changing()
    fallback()
    failures()
    print("All checks passed")


if __name__ == "__main__":
    main()
