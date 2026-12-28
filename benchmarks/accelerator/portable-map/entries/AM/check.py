"""Check exact output, callback ordering and the unrestricted direct path."""

import sys

from candidate import run


def classify(x):
    if x == 0:
        return None
    if x == 1:
        return False
    return x - 2


def check_result(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for left, right in zip(actual, expected):
        assert type(left) is type(right) and left == right


def exercise(function, items):
    seen = []

    def record(item):
        seen.append(item)
        return function(item)

    expected = tuple(function(x) for x in items)
    check_result(run(record, items), expected)
    assert len(seen) <= len(items)
    assert tuple(dict.fromkeys(seen)) == tuple(dict.fromkeys(items))
    positions = iter(items)
    for item in seen:
        assert item in positions


def forbidden(*args):
    raise AssertionError("compared or hashed an unsupported input")


class StrictMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=StrictMeta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class Number(int):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def direct_only(items):
    seen = []

    def record(x):
        seen.append(x)
        return type(x) is int

    result = run(record, items)
    check_result(result, tuple(type(x) is int for x in items))
    assert len(seen) == len(items)
    assert all(a is b for a, b in zip(seen, items))


def failure(items, error):
    seen = []

    def fail(x):
        seen.append(x)
        if x == -9:
            raise error("stop")
        return x

    try:
        run(fail, items)
    except Exception as exc:
        expected = RuntimeError if error is StopIteration else error
        assert type(exc) is expected and seen[-1] == -9
        assert seen.count(-9) == 1
    else:
        raise AssertionError("callback error was lost")


def main():
    check_result(run(classify, ()), ())
    check_result(run(classify, (0, 1, 2, 4, 1)), (None, False, 0, 2, False))
    check_result(run(classify, (0, 1, 2) * 400), (None, False, 0) * 400)
    exercise(classify, (1,) * 4097)
    exercise(classify, tuple(range(1024)) * 4)
    repeated = tuple(range(16)) * 64
    interruption = (1,) + tuple(range(100, 1123))
    exercise(classify, repeated + interruption + repeated[::-1])
    exercise(classify, (7, 7) + tuple(range(700)))
    cold = tuple(range(1000, 4117))
    warm = tuple((i * 7) % 21 for i in range(6199))
    for batch in (cold + warm, warm + cold, cold + warm + cold, warm + cold + warm):
        exercise(classify, batch)
    exercise(classify, tuple(i // 2 for i in range(16001)))
    modulus = sys.hash_info.modulus
    exercise(classify, (modulus, 0, -modulus, 2 * modulus, -1, -2) * 300)
    labels = tuple("bin" + str(i) for i in range(2311)) + ("Slip", "CUT", "Slip") * 501
    exercise(str.lower, labels)
    exercise(bytes.upper, tuple(x.encode("ascii") for x in labels[::-1]))
    for size in (1, 63, 64, 65, 1023, 1024, 1025):
        exercise(classify, tuple(i % 5 for i in range(size)))

    for odd in (False, 1.0, "1", b"1", Number(1), Opaque(), {}):
        direct_only((1,) * 2112 + (odd,))
        if type(odd) is not str and type(odd) is not bytes:
            direct_only((odd,) * 100)
    direct_only((0.0, -0.0, True, 1, {}, Number(7), Opaque()) * 23)
    for error in (StopIteration, KeyError, ValueError):
        failure((1, -9, 3), error)
        failure((-9,) * 128, error)
        failure(cold + (-9,), error)
        failure((2, -9, 3) * 100, error)
        failure((2,) * 1024 + (2, -9, 1) * 400, error)
        failure((1, -9) + cold + warm, error)
        failure((1, -9) + warm + (False,), error)

    calls = []

    def record(x):
        calls.append(x)
        return x

    for _ in range(2):
        calls.clear()
        check_result(run(record, warm), warm)
        assert calls
    print("Passed direct, changing, repeated, mixed, collision and exception cases.")


if __name__ == "__main__":
    main()
