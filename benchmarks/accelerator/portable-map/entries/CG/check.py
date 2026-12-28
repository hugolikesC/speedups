"""Deterministic checks for the map contract and changes of traffic."""

from candidate import run


def transform(x):
    if type(x) is str:
        x = ord(x[-1])
    elif type(x) is bytes:
        x = x[-1]
    return (None, False, 0, x - 3, (x, x * x))[x % 5]


def compare(items):
    calls = []

    def record(x):
        calls.append(x)
        return transform(x)

    want = tuple(map(transform, items))
    got = run(record, items)
    assert type(got) is tuple and len(got) == len(want)
    assert all(type(a) is type(b) and a == b for a, b in zip(got, want))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    for x in calls:
        assert any(y == x for y in remaining)
    return calls


def forbidden(*args):
    raise AssertionError("compared or hashed an unsupported key")


class HostileType(type):
    __eq__ = __hash__ = forbidden


class Hostile(metaclass=HostileType):
    __lt__ = __eq__ = __hash__ = __bool__ = forbidden


class AlmostInt(int):
    __lt__ = __eq__ = __hash__ = forbidden


class AlmostText(str):
    __lt__ = __eq__ = __hash__ = forbidden


class AlmostBytes(bytes):
    __lt__ = __eq__ = __hash__ = forbidden


def fallback(items):
    calls = []

    def keep(x):
        calls.append(x)
        return None

    reply = run(keep, items)
    assert type(reply) is tuple and len(reply) == len(calls) == len(items)
    for x, call, out in zip(items, calls, reply):
        assert x is call and out is None


def errors(items, value, exception):
    calls = []

    def fail(x):
        calls.append(x)
        if x == value:
            raise exception
        return x

    try:
        run(fail, items)
    except Exception as caught:
        if type(exception) is StopIteration:
            assert type(caught) is RuntimeError
        else:
            assert caught is exception
    else:
        raise AssertionError("callback failure was swallowed")
    assert calls[-1] == value and calls.count(value) == 1


def main():
    assert run(abs, (3, -4, 3, 0)) == (3, 4, 3, 0)
    assert run(abs, ()) == ()
    assert compare((1,) * 200) == [1]
    collision = (-1, -2, 0, 1, -(1 << 450), (1 << 61) - 1)
    compare(collision * 100)
    compare(tuple("desk " + str(i % 47) for i in range(3000)))
    compare(tuple(bytes((i % 31,)) for i in range(3000)))
    cold = tuple(range(10000, 12048))
    hot = tuple(i % 7 for i in range(2048))
    shifted = hot[:-1] + (50,)
    assert compare(cold + cold[::-1]) == list(cold)
    assert compare(hot + cold + hot) == list(range(7)) + list(cold)
    compare(cold + hot + hot + shifted + cold + cold[::-1] + hot + (9,))
    a = (1,) * 64 + tuple(range(100, 2084))
    b = (2,) * 64 + tuple(range(4000, 5984))
    compare(a + b + a + b + cold)
    assert run(lambda x: x + 1, hot) == tuple(x + 1 for x in hot)
    assert run(lambda x: x - 1, hot) == tuple(x - 1 for x in hot)
    for x in (Hostile(), AlmostInt(1), AlmostText("a"), AlmostBytes(b"a"),
              True, 0.0, {"a": 1}):
        fallback((x,) * 200)
        fallback(hot * 5 + (x,))
    fallback((0, False, 1.0, 1, True, b"a", "a") * 60)
    fallback(("a",) * 300 + (AlmostText("a"),))
    fallback((b"a",) * 300 + (AlmostBytes(b"a"),))
    for seq, target in (((1, 2, 3), 2), ((9,) * 100, 9), (cold, 10042),
                        (hot, 3), (hot + shifted, 50), (cold + hot, 3)):
        for exception in (StopIteration(), ValueError("bad item"), KeyError(target)):
            errors(seq, target, exception)
    print("PASS direct, reuse, changing traffic, mixed types and errors")


if __name__ == "__main__":
    main()
