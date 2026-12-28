"""Independent checks for batch-local mapping."""

from sys import hash_info

from candidate import run


def verify(items, transform):
    calls = []

    def record(value):
        calls.append(value)
        return transform(value)

    expected = tuple(transform(x) for x in items)
    actual = run(record, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(x) is type(y) and x == y for x, y in zip(actual, expected))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    positions = iter(items)
    assert all(value in positions for value in calls)
    return len(calls)


def forbidden(*args):
    raise AssertionError("unexpected comparison, hash or truth test")


class Guard(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Token(metaclass=Guard):
    __eq__ = __ne__ = __lt__ = __hash__ = __bool__ = forbidden


class Tagged(int):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


def verify_direct(items):
    calls = []

    def record(value):
        calls.append(value)
        return type(value).__name__

    actual = run(record, items)
    assert type(actual) is tuple and actual == tuple(type(x).__name__ for x in items)
    assert len(calls) == len(items) and all(x is y for x, y in zip(calls, items))


def verify_error(items, target, error):
    seen = []

    def transform(x):
        seen.append(x)
        if x == target:
            raise error
        return x

    try:
        run(transform, items)
    except Exception as caught:
        if isinstance(error, StopIteration):
            assert type(caught) is RuntimeError
        else:
            assert caught is error
    else:
        raise AssertionError("callback error lost")
    assert seen[-1] == target and seen.count(target) == 1


def check():
    assert run(lambda x: x // 10, (72, 80, 0, 72)) == (7, 8, 0, 7)
    assert verify((), forbidden) == 0
    values = (None, False, 0, True, 1, "", b"")
    for n in (1, 63, 64, 65, 255, 256, 511, 512, 513, 4095, 4096, 4097, 8193):
        verify(tuple(i % 7 for i in range(n)), values.__getitem__)

    cold = tuple(range(100, 8500))
    hot = (4, 0, 1, 4, 3, 1, 0) * 1500
    for stream in (cold, hot):
        verify(stream, lambda x: x + 1)
    for stream in (cold + hot, hot + cold, hot + cold + hot, cold + hot + cold):
        assert verify(stream, lambda x: 5 * x - 7) < len(stream)

    # Force several table resets and a miss after a long cached prefix.
    waves = tuple(i // 2 for i in range(20000))
    assert verify(waves, lambda x: -x) < len(waves)
    verify(hot + (77,) + hot, lambda x: x + 11)
    verify(hot + (77,) + hot, lambda x: x - 11)
    verify((-1, -2, 0, hash_info.modulus, 2 * hash_info.modulus) * 600, lambda x: x)
    verify(tuple("shelf-" + str(i % 19) for i in range(4300)), str.upper)
    verify(tuple(bytes((i % 5, 255)) for i in range(8500)), bytes.hex)
    assert verify((b"roll",) * 9000, lambda x: None) == 1

    token = Token()
    for suffix in (True, 1.0, "1", b"1", Tagged(1), {}, token):
        verify_direct((1,) * 9000 + (suffix,))
    for group in ((token,), (Tagged(1),), (True, False), (1.0,), ({}, []),
                  (0, False, 1, True, "1", b"1", token, 0.0)):
        verify_direct(group * 100)

    for batch, target in (((1, 2, 3), 2), (cold, cold[-1]), ((5,) * 512, 5),
                          (hot, 3), (hot + (77,) + hot, 77), ((True,) * 80, True)):
        for error in (StopIteration("early"), KeyError("absent"), ValueError("bad")):
            verify_error(batch, target, error)
    print("All batch checks passed")


if __name__ == "__main__":
    check()
