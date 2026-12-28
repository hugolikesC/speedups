"""Check values, types, callback order, fallback isolation and error behavior."""

import candidate


def test_map(items, transform, once=False):
    calls = []

    def record(x):
        calls.append(x)
        return transform(x)

    expected = tuple(map(transform, items))
    actual = candidate.run(record, items)
    assert type(actual) is tuple and actual == expected
    assert all(type(a) is type(b) for a, b in zip(expected, actual))
    order = tuple(dict.fromkeys(items))
    assert tuple(dict.fromkeys(calls)) == order
    remaining = iter(items)
    assert all(x in remaining for x in calls)
    if once:
        assert tuple(calls) == order


def forbidden(*args):
    raise AssertionError("comparison or hashing during direct evaluation")


class Guard(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Hostile(metaclass=Guard):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


class Number(int, metaclass=Guard):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


def check_direct(items):
    calls = []

    def record(x):
        calls.append(x)
        return None

    result = candidate.run(record, items)
    assert type(result) is tuple and result == (None,) * len(items)
    assert len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))


def check_error(items, error):
    calls = []

    def fail(x):
        calls.append(x)
        if x == -1:
            raise error
        return x

    try:
        candidate.run(fail, items)
    except Exception as exc:
        if isinstance(error, StopIteration):
            assert isinstance(exc, RuntimeError)
        else:
            assert exc is error
    else:
        raise AssertionError("callback error was lost")
    assert calls[-1] == -1 and calls.count(-1) == 1


def main():
    assert candidate.run(abs, ()) == ()
    assert candidate.run(abs, (-4, 0, -1, -4)) == (4, 0, 1, 4)
    for n in (0, 1, 15, 16, 2047, 2048, 2049, 4097):
        test_map((0, 1, 2, 3) * (n // 4) + tuple(range(n % 4)),
                 lambda x: (False, None, 0, True)[x], n >= 16)

    base = tuple(range(2048))
    hot = tuple(i % 53 for i in base)
    # An initially distinct block, a permutation, a complete replay and a late miss.
    path = base + base[::-1] * 2 + hot + hot[:-1] + (-2,) + (11,)
    test_map(path, lambda x: x * 3 - 1, True)
    test_map(hot * 2 + tuple(range(5000, 16000)) + hot * 3, abs)
    test_map(tuple(range(10000)) + hot * 2, lambda x: -x)
    test_map(tuple((i * 41) % 2731 for i in range(15000)), lambda x: x // 7)
    test_map((-1, -2, 1 << 200, -(1 << 200)) * 2200, abs, True)
    test_map(tuple("shelf " + str(i % 127) for i in range(9800)), str.upper, True)
    test_map(tuple(bytes((i % 83, 0)) for i in range(9100)), bytes.hex, True)

    odd = Hostile()
    for items in ((1, True, False, 0, 1.0) * 20, (False,) * 50, (1.0,) * 40,
                  (odd,) * 50, (Number(3),) * 40, ({}, []) * 40,
                  (1,) * 9000 + (Number(1),), ("a",) * 9000 + (b"a",),
                  (3,) * 9000 + (odd,), (1,) * 9000 + (True,)):
        check_direct(items)

    for items in ((-1,), tuple(range(31)) + (-1,), (1, 1, -1) * 30,
                  hot + (0, 1, -1, 3), (True,) * 100 + (-1,)):
        for error in (StopIteration(), ValueError("bad item"), KeyError("callback")):
            check_error(items, error)

    calls = []

    def echo(x):
        calls.append(x)
        return x

    for _ in range(2):
        calls.clear()
        assert candidate.run(echo, hot) == hot
        assert calls == list(range(53))
    print("Passed map, order, type, fallback, error and per-call isolation checks.")


if __name__ == "__main__":
    main()
