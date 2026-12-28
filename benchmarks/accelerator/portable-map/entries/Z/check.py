"""Value, ordering and failure checks for a one-call map."""

from candidate import run


def checked(function, items):
    calls = []

    def observe(x):
        calls.append(x)
        return function(x)

    expected = tuple(map(function, items))
    actual = run(observe, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want

    # Calls must be an ordered subsequence containing every first occurrence.
    stream = iter(items)
    assert all(any(x == value for x in stream) for value in calls)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    return actual


def classify(x):
    if x == 0:
        return None
    if x == 1:
        return False
    if x == 2:
        return 0
    return x * 3 - 1


def batches():
    assert run(classify, ()) == ()
    assert run(classify, (-2, 1, 0, 2, -2)) == (-7, False, None, 0, -7)
    checked(classify, (1,) * 129)
    checked(classify, tuple(range(64)))
    checked(classify, tuple(range(120)) + (7,))
    checked(classify, (0, -1, -2, 1, 2, 2**130, -(2**130)) * 51 + (0, -1))
    checked(str.upper, ("flour", "café", "paper", "tea") * 63 + ("flour",))
    checked(bytes.lower, (b"A", b"b", b"\xff", b"two") * 73)
    checked(classify, tuple(i % 17 for i in range(1024)) + (1, 0) * 512)
    # Match the proposed period at its first boundary but break it later.
    checked(classify, (0, 1, 2, 3) * 29 + (1, 3, 2, 0))

    keys = tuple(i * (2**61 - 1) for i in range(-12, 13))
    checked(classify, keys * 13 + keys[:6])
    ramp = tuple(range(4310))
    hot = tuple((i * i + 3 * i) % 23 for i in range(6800))
    checked(classify, ramp + hot)
    checked(classify, hot + ramp)

    # Full table hit, partial hit with both endpoints present, exact replay
    # and a final one-element hit returning a value other than a tuple.
    a = (0, 1, 2, 3) * 512
    b = a[::-1]
    c = b[:500] + (9,) + b[501:]
    data = a + b + c + tuple(list(c)) + (0,)
    saved = checked(classify, data)
    checked(lambda x: x + 4, data)
    assert saved == tuple(map(classify, data))
    checked(classify, data)


def forbidden(*args):
    raise AssertionError("unsafe use of an unsupported key")


class BadType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class BadKey(metaclass=BadType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = __bool__ = forbidden


class BadInt(int):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def unsupported():
    dangerous = BadKey()
    prefix = (1,) * 8300
    for items in (
        (True, False) * 50, (1, True, 1.0) * 40, (-0.0, 0.0) * 60,
        ("x", b"x") * 100, (dangerous,) * 100, (BadInt(1),) * 100,
        prefix + (True,), prefix + (BadInt(1),), prefix + (dangerous,),
        prefix + ({},), (b"x",) * 80 + ("x",),
    ):
        calls = []

        def observe(item):
            calls.append(item)
            return None

        result = run(observe, items)
        assert type(result) is tuple and result == (None,) * len(items)
        assert len(calls) == len(items)
        assert all(actual is original for actual, original in zip(calls, items))


def failures():
    base = (1, 2, 3, 4) * 512
    for items in ((1, 8, 3), (8,) * 75, tuple(range(128)), (2, 8, 3) * 35,
                  base + base[:100] + (8,) + base[101:], (1, True, 8) * 36):
        for exc in (StopIteration, ArithmeticError, KeyError):
            calls = []

            def fail(x):
                calls.append(x)
                if x == 8:
                    raise exc("failed on eight")
                return x

            try:
                run(fail, items)
            except Exception as error:
                assert type(error) is (RuntimeError if exc is StopIteration else exc)
                assert calls[-1] == 8 and calls.count(8) == 1
            else:
                raise AssertionError("callback exception lost")


if __name__ == "__main__":
    batches()
    unsupported()
    failures()
