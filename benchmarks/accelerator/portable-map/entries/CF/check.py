"""Deterministic functional, callback order and error checks."""

from candidate import run


def grade(x):
    if x == -2:
        return None
    if x == -1:
        return False
    return x * 3


def check_result(fn, items):
    actual = run(fn, items)
    expected = tuple(fn(item) for item in items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want


def changing():
    cold = tuple(range(100, 4196))
    hot = (-2, -1, 0, 1, 2) * 1024
    first = tuple(dict.fromkeys(hot))
    for items, expected_calls in ((cold + hot, cold + first), (hot + cold, first + cold)):
        calls = []

        def observed(x):
            calls.append(x)
            return grade(x)

        answer = run(observed, items)
        assert answer == tuple(map(grade, items))
        assert tuple(calls) == expected_calls
        check_result(grade, items)
    check_result(grade, hot + cold + hot)
    check_result(grade, hot + hot[:1023] + (9001,))
    check_result(grade, hot + hot[:2] + cold)
    check_result(grade, tuple((1 << 152) + i // 2 for i in range(10240)))
    check_result(grade, tuple(range(9000)))
    for n in (63, 64, 65, 1023, 1024, 1025, 2049):
        check_result(str.upper, tuple("shelf" + str(i % 9) for i in range(n)))
        check_result(bytes.lower, tuple(b"BIN-%d" % (i % 7) for i in range(n)))


def forbidden(*args):
    raise AssertionError("unexpected operation on input")


class HostileMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Hostile(metaclass=HostileMeta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class SubInt(int):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def fallback():
    obj = Hostile()
    sub = SubInt(1)
    for items in ((obj,) * 90, (sub,) * 90, (True, False) * 80, (0.0, -0.0) * 64,
                  ({"shelf": 1},) * 128, (1, 1.0, True, None, "a", b"a", obj) * 50,
                  (1,) * 5000 + (sub,), (1,) * 5000 + (True,), ("a",) * 5000 + (obj,)):
        seen = []

        def classify(item):
            seen.append(item)
            return type(item) is int

        actual = run(classify, items)
        assert type(actual) is tuple and len(actual) == len(items) == len(seen)
        for original, observed, answer in zip(items, seen, actual):
            assert observed is original
            assert answer is (type(original) is int)


def errors():
    cold = tuple(range(100, 1124))
    hot = (1, 2, 3, 4) * 256
    for items, bad in (((0, 1), 1), ((8,) * 80, 8), (cold, 1123), (hot, 3),
                       (hot + cold, 811), (cold + hot, 105), (hot + (9,) * 100, 9),
                       (hot + hot[:-1] + (9,), 9), ((9,) * 200 + (False,), 9)):
        for error, expected in ((StopIteration, RuntimeError), (ValueError, ValueError),
                                (KeyError, KeyError)):
            called = []

            def fail(x):
                called.append(x)
                if x == bad:
                    raise error("callback failure")
                return x

            try:
                run(fail, items)
            except expected as exc:
                assert type(exc) is expected and called[-1] == bad
            else:
                raise AssertionError("callback error lost")


def check():
    assert run(grade, ()) == ()
    assert run(grade, (2, -1, -2, 0, 2)) == (6, False, None, 0, 6)
    assert run(grade, (-2,) * 250) == (None,) * 250
    jobs = (1, 2, 1, 2) * 64
    saved = run(lambda x: x + 1, jobs)
    assert run(lambda x: x - 1, jobs) == (0, 1, 0, 1) * 64
    assert saved == (2, 3, 2, 3) * 64
    changing()
    fallback()
    errors()


if __name__ == "__main__":
    check()
