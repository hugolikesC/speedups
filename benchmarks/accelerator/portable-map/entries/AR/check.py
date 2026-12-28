"""Check exact output types, call order, and both sides of the reuse boundary."""

import sys

import candidate


def forbid(*args):
    raise AssertionError("unexpected comparison or hash")


class SensitiveType(type):
    __eq__ = __ne__ = __hash__ = forbid


class Sensitive(metaclass=SensitiveType):
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = __hash__ = forbid


class SpecialInt(int, metaclass=SensitiveType):
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = __hash__ = forbid


def ordinary(items, function):
    calls = []

    def observe(item):
        calls.append(item)
        return function(item)

    expected = tuple(map(function, items))
    result = candidate.run(observe, items)
    assert type(result) is tuple and result == expected
    assert all(type(a) is type(b) for a, b in zip(result, expected))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    positions = iter(items)
    assert all(x in positions for x in calls)


def direct_only(items):
    calls = []

    def observe(item):
        calls.append(item)
        return type(item) is bool

    result = candidate.run(observe, items)
    assert type(result) is tuple and len(result) == len(items)
    assert all(value is (type(item) is bool) for value, item in zip(result, items))
    assert len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))


def failures(items, error):
    calls = []

    def compute(item):
        calls.append(item)
        if item == -7:
            raise error("failure")
        return item

    expected = RuntimeError if error is StopIteration else error
    try:
        candidate.run(compute, items)
    except expected as exc:
        assert type(exc) is expected
    else:
        raise AssertionError("callback error lost")
    assert calls[-1] == -7 and calls.count(-7) == 1 and 99999 not in calls


def tagged(x):
    return (None, False, 0, True, 1, -2)[x % 6]


def main():
    assert candidate.run(abs, (-3, 0, 8, -3)) == (3, 0, 8, 3)
    ordinary((), abs)
    ordinary((1,), tagged)
    for size in (31, 32, 33, 2048, 4096, 4097, 8193):
        ordinary((0,) * size, tagged)
        ordinary(tuple(i % 19 for i in range(size)), tagged)

    dense = tuple(i % 23 for i in range(8192))
    sparse = tuple(range(100, 6300))
    ordinary(sparse + dense, tagged)
    ordinary(dense + sparse, tagged)
    ordinary(tuple("row" + str(i % 7) for i in range(9000)), str.upper)
    ordinary((b"", b"aa", b"x", b"z") * 3300, bytes.hex)
    m = sys.hash_info.modulus
    ordinary((-1, -2, 0, m, -m, 2 * m, 1 << 260) * 800, abs)

    # Partial hits, a full hit in another order, a capacity reset and repeats.
    a = tuple(range(2047)) + (0,)
    b = (0,) + tuple(range(2047, 4094))
    c = tuple(range(5000, 7048))
    ordinary(a + b + a[::-1] + c + c + b, tagged)
    for values in (
        (True, False) * 40, (1.0,) * 50, (SpecialInt(3),) * 70,
        (Sensitive(),) * 90, ({"v": 1}, [3]) * 27,
        (1,) * 9000 + (True,), (0,) * 5000 + (SpecialInt(0),),
        (b"ab",) * 8200 + ("ab",), ("xyz",) * 8193 + (Sensitive(),),
    ):
        direct_only(values)

    for error in (StopIteration, ValueError, KeyError):
        failures((-7,) * 64, error)
        for prefix in ((), (1, 2), (1,) * 400, (1,) * 8192, tuple(range(64))):
            failures(prefix + (-7, 99999), error)

    calls = []

    def record(x):
        calls.append(x)
        return x + 1

    repeated = (2, 0, 1) * 70
    for _ in range(2):
        calls.clear()
        assert candidate.run(record, repeated) == (3, 1, 2) * 70
        assert calls == [2, 0, 1]
    print("All checks passed")


if __name__ == "__main__":
    main()
