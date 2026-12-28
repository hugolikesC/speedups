"""Value, order, guard and exception checks for a single batch."""

from candidate import run


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected


def tag(x):
    if not x:
        return None
    if x == b"-":
        return False
    if x == b"0":
        return 0
    return x.upper()


def compare(items, function):
    expected = tuple(function(item) for item in items)
    seen = []

    def traced(item):
        seen.append(item)
        return function(item)

    same(run(traced, items), expected)
    # Each invocation can be assigned to a different position in input order.
    remaining = iter(items)
    for value in seen:
        assert value in remaining
    assert tuple(dict.fromkeys(seen)) == tuple(dict.fromkeys(items))


def forbidden(*args):
    raise AssertionError("comparison, hash or unwanted call")


class StrictType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=StrictType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class Derived(int, metaclass=StrictType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def passthrough(items):
    calls = []

    def describe(value):
        if type(value) is Opaque:
            result = "opaque"
        elif type(value) is Derived:
            result = "derived"
        elif type(value) is float:
            result = value.hex()
        elif type(value) is int:
            result = str(value)
        elif type(value) is bool:
            result = "bool"
        elif type(value) is bytes:
            result = "bytes"
        elif type(value) is str:
            result = "text"
        else:
            result = "container"
        calls.append(result)
        return result

    result = run(describe, items)
    assert len(calls) == len(items)
    same(result, tuple(calls))


def raises(items, error):
    visited = []

    def fail(x):
        visited.append(x)
        if x < 0:
            raise error("bad item")
        return None

    expected = RuntimeError if error is StopIteration else error
    try:
        run(fail, items)
    except expected:
        assert visited[-1] == -1 and -2 not in visited
    else:
        raise AssertionError("returned a partial result")


def main():
    same(run(forbidden, ()), ())
    labels = (b"up", b"", b"-", b"0", b"up")
    expected = (b"UP", None, False, 0, b"UP")
    same(run(tag, labels), expected)
    same(run(tag, labels * 50), expected * 50)
    same(run(lambda x: len(x), labels * 50), (2, 0, 1, 1, 2) * 50)

    fresh = tuple(b"box-%d" % i for i in range(4096))
    recurring = tuple(bytes([i % 41 + 65]) for i in range(6144))
    compare(fresh + recurring, tag)
    compare(recurring + fresh, tag)
    compare(recurring + (b"A",), tag)
    compare(recurring + (b"new",), tag)
    compare(("blue", "gold", "", "blue") * 1200, str.upper)
    compare((-1, -2, 0, 1 << 183, -(1 << 184)) * 500, lambda x: (x, x < 0))

    # Each new block preserves a common key but introduces many fresh keys.
    rolling = tuple(x for start in range(0, 7680, 1536)
                    for x in ((-1,) * 512 + tuple(range(start, start + 1536))))
    compare(rolling, lambda x: x % 19)

    passthrough((True, False) * 60)
    passthrough((0.0, -0.0, 1.0) * 40)
    passthrough((1, True, 1.0, False, 0) * 40)
    passthrough((Opaque(),) * 40)
    passthrough((Derived(7),) * 40)
    passthrough((7,) * 4096 + (Derived(7),))
    passthrough((b"a",) * 4096 + (Opaque(),))
    passthrough(("same",) * 4096 + (b"same",))
    passthrough((1,) * 4096 + ({}, [], Opaque()))

    for error in (StopIteration, KeyError, ValueError):
        raises((0, -1, -2), error)
        raises(tuple(range(300)) + (-1, -2), error)
        raises((2, 1, 2, -1, -2) * 120, error)
        raises((3,) * 2048 + (3, 4, -1, -2) * 40, error)
        raises((3,) * 2048 + (-1,), error)


if __name__ == "__main__":
    main()
