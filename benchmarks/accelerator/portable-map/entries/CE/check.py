"""Check exact results, call order, unsafe keys and failure paths."""

from candidate import run


def convert(key):
    if type(key) is str:
        key = sum(map(ord, key))
    elif type(key) is bytes:
        key = sum(key)
    return (None, False, 0, 1, True, "blue", (key,))[key % 7]


def regular(items):
    expected = tuple(map(convert, items))
    seen = []

    def record(key):
        seen.append(key)
        return convert(key)

    actual = run(record, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want
    assert tuple(dict.fromkeys(seen)) == tuple(dict.fromkeys(items))
    positions = iter(items)
    for key in seen:
        assert any(item == key for item in positions)


def forbidden(*args):
    raise AssertionError("unsafe comparison or hash")


class Meta(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Hostile(metaclass=Meta):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


class Text(str):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


def direct_only(items):
    seen = []

    def record(value):
        seen.append(value)
        return False

    reply = run(record, items)
    assert type(reply) is tuple and len(reply) == len(items)
    assert all(value is False for value in reply)
    assert len(seen) == len(items)
    assert all(x is y for x, y in zip(seen, items))


def failure(items, key, error):
    seen = []

    def convert_or_fail(value):
        seen.append(value)
        if value == key:
            raise error("broken input")
        return value

    try:
        run(convert_or_fail, items)
    except Exception as exc:
        expected = RuntimeError if error is StopIteration else error
        assert type(exc) is expected
        assert seen[-1] == key and seen.count(key) == 1
    else:
        raise AssertionError("missing exception")


def main():
    assert run(len, ()) == ()
    assert run(len, ("red", "amber", "", "red")) == (3, 5, 0, 3)
    regular(())
    regular((4,))
    for n in (63, 95, 96, 127, 511, 512, 513, 576, 577, 1025):
        regular(tuple(i % 7 for i in range(n)))
    fresh = tuple(range(4500))
    repeat = (0, -1, -2, 11, 12) * 900
    regular(fresh + repeat)
    regular(repeat + fresh)
    regular(fresh + repeat + fresh[::-1])
    regular(tuple(range(512)) * 3)
    regular(tuple(str(i % 13) for i in range(2000)))
    regular(tuple(bytes((i % 3, i % 11)) for i in range(1500)))
    regular(("main",) * 250 + ("side",) + ("main",) * 261)
    regular((-1, -2, 1 << 190, -(1 << 211)) * 90)
    regular(tuple(i // 2 for i in range(12000)))

    trap = Hostile()
    direct_only((trap,) * 151)
    direct_only((Text("x"),) * 200)
    direct_only((False, True) * 300)
    direct_only((1.0, -0.0) * 400)
    direct_only(({}, []) * 90)
    direct_only((1, 0) * 700 + (True, False))
    direct_only(("x",) * 1200 + (b"x",))
    direct_only(("x",) * 1200 + (Text("x"),))
    direct_only((9,) * 1200 + (trap,) + (9,) * 1200)

    for error in (KeyError, ValueError, StopIteration):
        failure((0, 1, 2), 1, error)
        failure(tuple(range(1100)), 600, error)
        failure((2, 4, 6) * 200, 4, error)
        failure((0,) * 510 + (8, 2), 8, error)
        failure((1,) * 512 + (False,), False, error)
    keys = ("mix",) * 1100
    assert run(lambda x: 17, keys) == (17,) * len(keys)
    assert run(lambda x: None, keys) == (None,) * len(keys)


if __name__ == "__main__":
    main()
