"""Deterministic checks for a single pure map."""

from sys import hash_info

from candidate import run


def exact(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b


def forbidden(*args):
    raise AssertionError("unsupported input compared or hashed")


class Meta(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Object(metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


class Number(int, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


def unsupported(items):
    calls = []

    def describe(item):
        calls.append(item)
        return type(item).__name__

    exact(run(describe, items), tuple(type(item).__name__ for item in items))
    assert len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))


def supported(items, operation):
    calls = []

    def convert(item):
        calls.append(item)
        return operation(item)

    expected = tuple(operation(x) for x in items)
    for _ in range(2):
        calls.clear()
        exact(run(convert, items), expected)
        assert len(calls) < len(items)
        # The calls form a subsequence that includes all first occurrences in order.
        source = iter(items)
        assert all(key in source for key in calls)
        assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))


def failure(items, bad, error):
    calls = []

    def convert(value):
        calls.append(value)
        if value == bad:
            raise error("test")
        return value

    try:
        run(convert, items)
    except Exception as exc:
        assert type(exc) is (RuntimeError if error is StopIteration else error)
    else:
        raise AssertionError("missing callback error")
    assert calls[-1] == bad and calls.count(bad) == 1


def main():
    exact(run(forbidden, ()), ())
    exact(run(abs, (-8, 1, 0)), (8, 1, 0))
    options = (False, None, 0, b"", "")
    exact(run(options.__getitem__, (1, 0, 2, 4, 3) * 48),
          (None, False, 0, "", b"") * 48)

    unsupported((False, True) * 40)
    unsupported((1, True, 1.0, False, 0, 0.0) * 60)
    unsupported((0.5, -3.5) * 138)
    unsupported(({}, [], {}, None) * 96)
    unsupported((Object(),) * 300)
    unsupported((Number(1),) * 300)
    unsupported((1,) * 9001 + (Number(1),))
    unsupported(("text",) * 1024 + (Object(),))
    unsupported((b"word",) * 1024 + ("word",))
    unsupported((2,) * 300 + (True,))

    cold = tuple(range(4608))
    hot = tuple(-1 - i % 17 for i in range(9217))
    supported(cold + hot, lambda x: x * x - x)
    supported(hot + cold, lambda x: -x)
    supported(tuple((i + 1) // 2 for i in range(4096)), lambda x: -x)
    supported((b"blue", b"RED", b"blue") * 5000, bytes.lower)
    supported(("Ítem", "Switch", "SWITCH") * 1211, str.casefold)
    supported(("fixed",) * 4096, str.upper)
    supported((7,) * 8193, lambda x: None)
    supported(tuple(i * hash_info.modulus for i in range(-6, 7)) * 63, abs)
    # Each block begins with a repetition and then contributes many new keys.
    many = tuple(block * 2048 + max(i, 1) for block in range(6) for i in range(2048))
    supported(many, lambda x: x + 1)
    supported(many + (33,) * 2048 + (22, 33) * 1024, lambda x: x % 7)

    for error in (StopIteration, KeyError, ValueError):
        failure((0, 1, 2), 1, error)
        failure(tuple(range(1000)), 999, error)
        failure((3,) * 128, 3, error)
        failure((2, 3, 4) * 256, 4, error)
        failure((1, 2) * 1024 + (2, 3) * 1024 + (9,), 3, error)
        failure(cold + (9,) * 9000, 4300, error)
    print("Portable map checks passed")


if __name__ == "__main__":
    main()
