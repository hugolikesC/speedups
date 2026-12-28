"""Differential checks for order, admission, error handling and isolation."""

from sys import hash_info

import candidate


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert actual == expected


def check(function, items):
    calls = []

    def record(item):
        calls.append(item)
        return function(item)

    expected = tuple(function(item) for item in items)
    actual = candidate.run(record, items)
    exact(actual, expected)
    # Every call must correspond to a position in order, with the first
    # occurrences in the same order as the job.
    positions = iter(items)
    for key in calls:
        assert key in positions
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))


def bin_label(code):
    if code[0] == 0:
        return None
    if code[0] == 1:
        return False
    return code[::-1]


def traffic():
    small = (b"\x02a", b"\x00", b"\x01", b"\x02a")
    exact(candidate.run(bin_label, small), (b"a\x02", None, False, b"a\x02"))
    exact(candidate.run(bin_label, ()), ())
    exact(candidate.run(bin_label, small * 128), (b"a\x02", None, False, b"a\x02") * 128)
    changing = tuple(x.to_bytes(3, "little") for x in range(5000))
    repeated = tuple(bytes((i % 256,)) for i in range(6400))
    check(bin_label, changing + repeated)
    check(bin_label, repeated + changing + repeated)
    check(bin_label, (b"\x01",) * 2048 + (b"\x02",) * 513)
    check(str.upper, tuple("bay-" + str(i % 11) for i in range(3500)))
    check(lambda x: (0, False, None)[x], (0, 1, 2) * 1100)
    check(lambda x: (x, x % 5), tuple(i // 4 for i in range(18000)))
    colliding = tuple(i * hash_info.modulus for i in range(-9, 10)) + (-1, -2)
    check(lambda x: -x, colliding * 110)
    for size in (1, 127, 128, 255, 256, 1023, 1024, 1025):
        check(abs, tuple(range(-size, 0)))
    keys = (1, 2, 3) * 512
    exact(candidate.run(lambda v: v + 1, keys), (2, 3, 4) * 512)
    exact(candidate.run(lambda v: v - 1, keys), (0, 1, 2) * 512)


def forbidden(*args):
    raise AssertionError("unexpected key operation")


class Guard(type):
    __eq__ = __hash__ = forbidden


class Opaque(metaclass=Guard):
    __eq__ = __hash__ = __lt__ = forbidden


class Count(int):
    __eq__ = __hash__ = __lt__ = forbidden


def fallback():
    obj = Opaque()
    prefix = (2, 3, 2, 3) * 800
    for items in ((True, False) * 256, (3.0, 2.5) * 256, (obj,) * 600,
                  (Count(7),) * 400, prefix + (Count(2),), prefix + (True,),
                  prefix + (obj,), prefix + (2.0,), prefix + (b"2",),
                  (b"a",) * 2200 + ("a",), ({"a": 1}, obj, []) * 200):
        received = []

        def record(value):
            received.append(value)
            return False

        exact(candidate.run(record, items), (False,) * len(items))
        assert len(received) == len(items)
        assert all(a is b for a, b in zip(received, items))


def errors():
    for inputs in ((9,), tuple(range(1024)), (1, 9, 1) * 500,
                   (1,) * 1024 + (1, 9) * 300, (1,) * 1500 + (9, True)):
        for exception in (KeyError, ValueError, StopIteration):
            seen = []

            def fail(item):
                seen.append(item)
                if item == 9:
                    raise exception("bad label")
                return item

            try:
                candidate.run(fail, inputs)
            except Exception as exc:
                expected = RuntimeError if exception is StopIteration else exception
                assert type(exc) is expected
                assert seen[-1] == 9 and seen.count(9) == 1
            else:
                raise AssertionError("callback error was lost")


if __name__ == "__main__":
    traffic()
    fallback()
    errors()
    print("All checks passed")
