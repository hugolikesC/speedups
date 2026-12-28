"""Deterministic, untimed checks of values, order, fallback and exceptions."""

import candidate


def classify(x):
    if x % 7 == 0:
        return None
    if x % 5 == 0:
        return False
    return x % 11


def check(items, function):
    calls = []

    def observed(x):
        calls.append(x)
        return function(x)

    expected = tuple(map(function, items))
    result = candidate.run(observed, items)
    assert type(result) is tuple and result == expected
    assert all(type(a) is type(b) for a, b in zip(result, expected))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    assert all(x in remaining for x in calls)
    return calls


class SensitiveType(type):
    def __eq__(self, other):
        raise AssertionError("compared a class by value")

    def __hash__(self):
        raise AssertionError("hashed a class")


class Hostile(metaclass=SensitiveType):
    def __eq__(self, other):
        raise AssertionError("compared an object")

    __lt__ = __eq__

    def __hash__(self):
        raise AssertionError("hashed an object")


class Numeric(int):
    def __hash__(self):
        raise AssertionError("hashed a subclass")


def fallback(items):
    calls = []

    def observe(value):
        assert value is items[len(calls)]
        calls.append(value)
        if type(value) is bool:
            return False
        if type(value) is int:
            return 0
        return None

    result = candidate.run(observe, items)
    assert type(result) is tuple and len(result) == len(calls) == len(items)
    for x, answer in zip(items, result):
        wanted = bool if type(x) is bool else int if type(x) is int else type(None)
        assert type(answer) is wanted


def errors():
    for items in ((4, -1, -2), tuple(range(245)) + (-1, -2),
                  (5,) * 4193 + (-1, -2) * 100,
                  (3,) * 128 + (-1, -2) + tuple(range(250))):
        for error in (StopIteration, KeyError, ValueError):
            def stop(x):
                if x == -1:
                    raise error("callback")
                assert x != -2
                return x

            try:
                candidate.run(stop, items)
            except Exception as exc:
                assert type(exc) is (RuntimeError if error is StopIteration else error)
            else:
                raise AssertionError("lost callback exception")


def main():
    assert candidate.run(abs, ()) == ()
    assert candidate.run(classify, (5, 0, 3, 11, 3)) == (False, None, 3, 0, 3)
    for n in (1, 63, 64, 127, 128, 129, 512):
        check((5,) * n, classify)

    traffic = (tuple(range(1701)) + (8, 9, 10) * 823 + tuple(range(801, 1907))
               + (4, 4, 4, 20) * 13 + (0,) * 5173 + tuple(range(2229)))
    check(traffic, classify)
    check(traffic[::-1], classify)
    check(tuple(x for i in range(5100) for x in (i, 0)), classify)
    cycle = tuple(range(3072))
    assert check(cycle * 4, classify) == list(cycle)
    check((0, -1, -2, 1 << 170, -(1 << 170), (1 << 61) - 1) * 201, classify)
    check(("plain", "wide", "", "wide", "mixed case") * 215, str.upper)
    check((b"", b"x", b"y", b"") * 127, bytes.upper)

    obj = Hostile()
    for x in (True, 1.0, Numeric(1), {}, obj):
        fallback((1,) * 2017 + (x,))
        fallback((x,) * 101)
    fallback(("a", b"a", obj, {}, False, 0.0, 0) * 42)
    fallback((b"a",) * 100 + ("a",))
    fallback(("a",) * 100 + (b"a",))
    errors()

    repeated = (5, 0, 11) * 151
    assert check(repeated, classify) == [5, 0, 11]
    check(repeated, lambda x: -x)
    assert check(repeated, classify) == [5, 0, 11]


if __name__ == "__main__":
    main()
