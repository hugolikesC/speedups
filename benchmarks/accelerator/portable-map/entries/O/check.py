"""Differential and error checks for one-shot mapping."""

from sys import hash_info

from candidate import run


def check(items):
    outputs = (None, False, 0, -7, b"ok", "ready", (1, 2))

    def value(item):
        i = item if type(item) is int else len(item) + item.count(item[:1])
        return outputs[i % len(outputs)]

    calls = []

    def recorded(item):
        calls.append(item)
        return value(item)

    expected = tuple(map(value, items))
    got = run(recorded, items)
    assert type(got) is tuple and len(got) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(got, expected))
    # Every call can be assigned to a later input position. First visits
    # must match the input's first visits exactly.
    remaining = iter(items)
    assert all(x in remaining for x in calls)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    return tuple(calls)


def forbidden(*args):
    raise AssertionError("unsupported key operation")


class Guard(type):
    __hash__ = __eq__ = __ne__ = __lt__ = forbidden


class Opaque(metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __lt__ = __getattribute__ = forbidden


class Number(int, metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __lt__ = forbidden


class Text(str, metaclass=Guard):
    __hash__ = __eq__ = __ne__ = __lt__ = forbidden


def check_direct(items):
    called = []

    def callback(item):
        called.append(item)
        return False

    answer = run(callback, items)
    assert type(answer) is tuple and len(answer) == len(items) == len(called)
    assert all(x is False for x in answer)
    assert all(x is y for x, y in zip(called, items))


def check_error(items, bad, exception):
    called = []

    def callback(x):
        called.append(x)
        if x == bad:
            raise exception
        return x

    try:
        run(callback, items)
    except Exception as error:
        if isinstance(exception, StopIteration):
            assert isinstance(error, RuntimeError)
        else:
            assert error is exception
    else:
        raise AssertionError("callback failure was lost")
    assert called[-1] == bad


def main():
    assert run(abs, (-8, 3, -8, 0)) == (8, 3, 8, 0)
    check(())
    check((0,))
    for n in (63, 64, 65, 511, 512, 513, 1025):
        check((0,) * n)
        check(tuple(i % 7 for i in range(n)))
        check(tuple(range(n)))

    fresh = tuple(range(3072))
    cycles = (7, -4, 13, 20, -1, 0, 12) * 900
    assert check(cycles) == cycles[:7]
    assert check(fresh + (9999,) * 1025) == fresh + (9999,)
    assert check((4, 4, 1, 6, 8, 11) * 129) == (4, 1, 6, 8, 11)
    assert check(fresh + cycles) == fresh + cycles[:7]
    check(cycles + fresh)
    assert check(fresh[:512] * 4) == fresh[:512]
    # Force repeated eviction with a duplicate followed by new keys.
    check(tuple(g * 512 + max(0, i - 1) for g in range(18) for i in range(512)))
    colliding = tuple((i % 13 - 6) * hash_info.modulus for i in range(1100))
    check((0, 0, 1 << 600, -(1 << 670)) + colliding)
    labels = tuple("box " + str(i) + "z" * (i % 19) for i in range(512))
    long = tuple("bin " + "a" * 513 + str(i % 11) for i in range(1539))
    check(labels + long)
    check(long + labels)
    check(tuple(s.encode("ascii") for s in labels + long))
    check((b"", b"", b"0", b"123") * 200)
    assert run(abs, cycles) == tuple(map(abs, cycles))
    assert run(lambda x: -x, cycles) == tuple(-x for x in cycles)

    for key in (True, 1.0, float("nan"), {}, [], Opaque(), Number(1), Text("a")):
        check_direct((key,) * 72)
        check_direct((1,) * 1024 + (key,))
    check_direct(("a",) * 1024 + (Text("a"),))
    check_direct((b"a",) * 1024 + ("a",))
    check_direct((1, True, 1.0, {}, Opaque()) * 101)

    for data, bad in (((1,), 1), (fresh, 3071), (cycles, -4),
                      ((0, 0, 1, 2) * 200, 2), ((0,) * 512 + (42,), 42)):
        check_error(data, bad, StopIteration("stop"))
        check_error(data, bad, LookupError("missing"))
    print("Mapping, types, call order, cache turnover and errors passed.")


if __name__ == "__main__":
    main()
