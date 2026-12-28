"""Deterministic checks for the ordered map and its fallback paths."""

import candidate


def homogeneous(items, transform):
    seen = []

    def traced(x):
        seen.append(x)
        return transform(x)

    want = tuple(map(transform, items))
    got = candidate.run(traced, items)
    assert type(got) is tuple and len(got) == len(want)
    assert all(type(x) is type(y) and x == y for x, y in zip(got, want))
    assert tuple(dict.fromkeys(seen)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    assert all(x in remaining for x in seen)
    return len(seen)


def forbidden(*args):
    raise AssertionError("input comparison or hashing")


class HostileType(type):
    __eq__ = __hash__ = forbidden


class Hostile(metaclass=HostileType):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


class Number(int):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


class Blob(bytes):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


def fallback(items):
    calls = []

    def visit(item):
        calls.append(item)
        return type(item) is bool

    got = candidate.run(visit, items)
    assert type(got) is tuple and len(got) == len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))
    assert all(flag is (type(x) is bool) for flag, x in zip(got, items))


def failed(items, target, exception):
    calls = []
    error = exception("test failure")

    def visit(x):
        calls.append(x)
        if x == target:
            raise error
        return None

    try:
        candidate.run(visit, items)
    except Exception as caught:
        if exception is StopIteration:
            assert type(caught) is RuntimeError
        else:
            assert caught is error
    else:
        raise AssertionError("error lost")
    assert calls[-1] == target and calls.count(target) == 1


def main():
    assert candidate.run(bytes.upper, ()) == ()
    assert candidate.run(bytes.upper, (b"ink", b"pen", b"ink")) == (b"INK", b"PEN", b"INK")
    values = (None, False, 0, "")
    for size in (1, 31, 32, 33, 511, 512, 513, 1031):
        homogeneous(tuple(x % 4 for x in range(size)), values.__getitem__)

    cold = tuple(str(i).encode("ascii") for i in range(8400))
    hot = tuple(("row-%d" % (i % 97)).encode("ascii") for i in range(2257))
    assert homogeneous(cold + hot, bytes.upper) < len(cold) + len(hot)
    homogeneous(hot + cold, bytes.upper)
    homogeneous(cold[:1800] + hot + cold[1800:], bytes.upper)
    homogeneous(tuple(i // 2 for i in range(9500)), lambda i: i - 9000)
    homogeneous((-1, -2, 1 << 250, -(1 << 250)) * 405, lambda i: i * i)
    words = tuple(str(i) for i in range(512))
    homogeneous(words + words + words[::-1] + words[:15], str.upper)

    repeated = (b"ink",) * 1025
    assert homogeneous(repeated, bytes.upper) == 1
    assert homogeneous(repeated, bytes.lower) == 1
    fallback((1,) * 1100 + (True, False, 1.0, 1))
    fallback((1, True) * 513)
    fallback((False, True) * 240)
    fallback((2.0,) * 600)
    fallback(({"x": 1},) * 96)
    fallback(("label",) * 560 + (b"label",))
    fallback((b"line",) * 850 + (Blob(b"line"),))
    fallback((2,) * 512 + (Number(2),))
    fallback((Hostile(),) * 128)
    fallback((0,) * 9000 + (Hostile(),))

    for exception in (StopIteration, ValueError, KeyError):
        failed((1, 2, 3), 2, exception)
        failed((7,) * 512, 7, exception)
        failed(tuple(range(512)), 271, exception)
        failed((0, 1) * 256 + (0, 1, 2, 3) * 128, 2, exception)
    print("Ordered map checks passed.")


if __name__ == "__main__":
    main()
