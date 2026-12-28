"""Functional checks for a one-shot batch map. No timing assumptions."""

from sys import hash_info

from candidate import run


def forbidden(*args):
    raise AssertionError("ineligible input was inspected")


class NoComparison(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Opaque(metaclass=NoComparison):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = __bool__ = forbidden


class DerivedInt(int):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


class DerivedText(str):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


class DerivedBytes(bytes):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


def direct_only(items):
    seen = []

    def fixed(value):
        seen.append(value)
        return False

    result = run(fixed, items)
    assert type(result) is tuple and len(result) == len(items) == len(seen)
    assert all(x is False for x in result)
    assert all(x is y for x, y in zip(seen, items))


def check_values(function, items, once=False):
    seen = []

    def observe(value):
        seen.append(value)
        return function(value)

    expected = tuple(map(function, items))
    result = run(observe, items)
    assert type(result) is tuple and len(result) == len(expected)
    assert all(type(x) is type(y) and x == y for x, y in zip(result, expected))
    first = tuple(dict.fromkeys(items))
    assert tuple(dict.fromkeys(seen)) == first
    remaining = iter(items)
    assert all(value in remaining for value in seen)
    if once:
        assert tuple(seen) == first


def output(x):
    return (None, False, 0, True, 1, -x, x * x)[x % 7]


def check_error(items, bad, error):
    seen = []

    def failing(x):
        seen.append(x)
        if x == bad:
            raise error("synthetic error")
        return x

    try:
        run(failing, items)
    except Exception as actual:
        expected = RuntimeError if error is StopIteration else error
        assert type(actual) is expected
        assert seen[-1] == bad and seen.count(bad) == 1
    else:
        raise AssertionError("missing exception")


def check():
    assert run(forbidden, ()) == ()
    assert run(lambda x: x * x - 2, (3, -2, 0, 3)) == (7, 2, -2, 7)
    check_values(output, (3,))
    check_values(output, (1,) * 10001, once=True)
    check_values(output, tuple(range(4096)), once=True)
    check_values(output, (0, 1, 2, 3, 4, 5, 6) * 400, once=True)
    colliding = (-2, -1, 0, hash_info.modulus, 2 * hash_info.modulus, -(1 << 350))
    check_values(output, colliding * 1500, once=True)

    # Delayed table fill, exact block repeat, hit in a different order,
    # late miss after a long cached prefix and a short final block.
    a = tuple(range(2048))
    b = tuple(range(1024, 3072))
    c = b[::-1]
    d = c[:-1] + (-9,)
    check_values(output, a + a + b + c + d + d + d[:101], once=True)
    labels = tuple("color %d" % (i % 19) for i in range(9307))
    catalog = tuple("sample %d" % i for i in range(4441))
    check_values(str.upper, catalog + labels, once=True)
    check_values(str.lower, labels + catalog, once=True)
    raw = tuple(s.encode("ascii") for s in labels + catalog + labels)
    check_values(bytes.upper, raw)
    check_values(bytes.lower, raw)
    check_values(len, (b"red", b"green", b"blue") * 40, once=True)
    check_values(bytes.upper, (b"red", b"green", b"blue") * 40, once=True)

    special = Opaque()
    for batch in (
        (True, False) * 20, (1, 1.0, True, False, 0) * 9,
        (float("nan"), 0.0, -0.0) * 19, (special,) * 20,
        ([], {}, {"a": 1}) * 10, (DerivedInt(2),) * 40,
        (DerivedText("key"),) * 20, (DerivedBytes(b"key"),) * 20,
        (4,) * 8193 + (True,), (4,) * 8193 + (DerivedInt(4),),
        ("key",) * 6000 + (special,), (b"key",) * 6000 + ("key",),
        ("key",) * 6000 + (DerivedText("key"),),
        (b"key",) * 6000 + (DerivedBytes(b"key"),),
    ):
        direct_only(batch)

    for error in (StopIteration, ValueError, KeyError):
        check_error((1, 2, 3), 2, error)
        check_error((7,) * 80, 7, error)
        check_error(tuple(range(120)), 119, error)
        check_error((0, 2, 1) * 40, 2, error)
        check_error(a + b + c + d, -9, error)
        check_error(tuple(range(9000)), 8000, error)
        check_error((1,) * 50 + (2.5, 3), 2.5, error)


if __name__ == "__main__":
    check()
    print("Batch map checks passed.")
