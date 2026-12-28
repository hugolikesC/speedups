"""Value, order, error and exact-type checks for the block mapper."""

import candidate


def eligible(items, function):
    calls = []

    def observe(item):
        calls.append(item)
        return function(item)

    result = candidate.run(observe, items)
    expected = tuple(map(function, items))
    assert type(result) is tuple and len(result) == len(expected)
    for actual, wanted in zip(result, expected):
        assert type(actual) is type(wanted) and actual == wanted
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    assert all(key in remaining for key in calls)


def forbidden(*args):
    raise AssertionError("unexpected key operation")


class HostileType(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Hostile(metaclass=HostileType):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


class Derived(int, metaclass=HostileType):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


def fallback(items):
    calls = []

    def observe(x):
        calls.append(x)
        return type(x) is int

    result = candidate.run(observe, items)
    assert type(result) is tuple and len(result) == len(items) == len(calls)
    assert all(a is b for a, b in zip(items, calls))
    assert all(y is (type(x) is int) for x, y in zip(items, result))


def errors(items, bad, error):
    calls = []

    def fail(x):
        calls.append(x)
        if x == bad:
            raise error("bad item")
        return x

    try:
        candidate.run(fail, items)
    except Exception as exc:
        assert type(exc) is (RuntimeError if error is StopIteration else error)
        assert calls[-1] == bad and calls.count(bad) == 1
    else:
        raise AssertionError("lost callback error")


def main():
    assert candidate.run(len, ("map", "", "atlas", "map")) == (3, 0, 5, 3)
    eligible((), len)
    eligible((b"x",), len)
    eligible((b"",) * 4097, lambda x: None)
    eligible(("fold",) * 64, lambda x: False)
    eligible(("sky", "snow", "paper", "rain", "", "café") * 1400, str.upper)
    eligible((-1, -2, 2**411, 0, -2**411, 4) * 49, lambda x: (False, 0, None)[x % 3])

    octets = tuple(bytes((i,)) for i in range(256))
    uniform = octets * 8
    reversed_block = uniform[::-1]
    fresh = tuple(i.to_bytes(3, "big") for i in range(4096))
    changed = (b"draft",) + uniform[1:]
    mixed_blocks = fresh + uniform * 2 + reversed_block + changed + fresh + (b"end",)
    eligible(mixed_blocks, lambda x: (None, False, 0, b"")[x[0] % 4])
    eligible(mixed_blocks[::-1], lambda x: x[::-1])
    eligible(uniform + (uniform[0],), lambda x: x + b".")
    seq = tuple(range(2048))
    rotated = seq[1:] + seq[:1]
    eligible(seq + rotated + rotated[::-1] + seq + (2047,), lambda x: -x)
    eligible(seq + tuple(x + 2048 for x in seq) + (2048,), lambda x: x * x)

    for odd in (True, 1.0, Derived(1), Hostile(), {}, [], "1", b"1"):
        fallback((1,) * 8192 + (odd,))
    fallback((Hostile(),) * 64)
    fallback((Derived(1),) * 32)
    fallback((True, False) * 256)
    fallback((1.0, 0.0, -0.0) * 21)
    fallback((b"a",) * 4096 + ("a",))
    fallback(({}, 1, True, b"x", "x", None) * 8)

    for error in (ValueError, KeyError, StopIteration):
        errors((1, 2, 3), 2, error)
        errors((5,) * 100, 5, error)
        errors(seq, 2047, error)
        errors((1, 2, 3) * 48, 3, error)
        errors(uniform + changed, b"draft", error)
        errors(uniform + (b"end",), b"end", error)

    assert candidate.run(len, uniform) == (1,) * len(uniform)
    assert candidate.run(lambda x: x[0], uniform) == tuple(range(256)) * 8


if __name__ == "__main__":
    main()
