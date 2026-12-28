"""Order, exact types, turnover, and exception checks for the portable map."""

from sys import hash_info

import candidate


def forbidden(*args):
    raise AssertionError("unexpected comparison, truth test or hash")


class TrapType(type):
    __eq__ = __ne__ = __hash__ = __lt__ = forbidden


class Trap(metaclass=TrapType):
    __eq__ = __ne__ = __hash__ = __lt__ = __bool__ = forbidden


class Number(int, metaclass=TrapType):
    __eq__ = __ne__ = __hash__ = __lt__ = forbidden


def classify(x):
    if type(x) is bool:
        return x
    if type(x) is int:
        return x + 1
    if type(x) is float:
        return x.hex()
    if type(x) is str:
        return x.upper()
    if type(x) is bytes:
        return x[::-1]
    return None


def check(items, function, direct=False):
    expected = tuple(function(x) for x in items)
    seen = []

    def record(x):
        seen.append(x)
        return function(x)

    result = candidate.run(record, items)
    assert type(result) is tuple and len(result) == len(expected)
    for actual, wanted in zip(result, expected):
        assert type(actual) is type(wanted) and actual == wanted
    if direct:
        assert len(seen) == len(items)
        assert all(x is y for x, y in zip(items, seen))
    else:
        assert tuple(dict.fromkeys(seen)) == tuple(dict.fromkeys(items))
        remaining = iter(items)
        assert all(x in remaining for x in seen)
    return seen


def errors(items):
    for cls in (ValueError, KeyError, StopIteration):
        failure = cls("test")
        seen = []

        def fail(x):
            seen.append(x)
            if type(x) is int and x == -9:
                raise failure
            return None

        try:
            candidate.run(fail, items)
        except Exception as caught:
            if cls is StopIteration:
                assert type(caught) is RuntimeError
            else:
                assert caught is failure
        else:
            raise AssertionError("missing callback exception")
        assert seen[-1] == -9


def main():
    assert candidate.run(lambda x: 2 * x + 1, (3, -4, 3, 0)) == (7, -7, 7, 1)
    assert candidate.run(forbidden, ()) == ()
    check((5,), classify)
    check((0,) * 64, lambda x: None)
    check(("fixed",) * 1001, lambda x: False)

    # Only the last item reveals that reuse would be unsafe.
    for tail in (True, 1.0, {}, [], Trap(), Number(1), b"1", "1"):
        check((1,) * 1025 + (tail,), classify, direct=True)
    for pattern in ((True, False), (0.0, -0.0), (Trap(),), (Number(1),),
                    (b"red", "red"), ("red", b"red"), (1, True, 1.0, [])):
        check(pattern * 100, classify, direct=True)

    keys = tuple(range(512))
    moved = keys + keys + keys[17:] + keys[:17] + keys[:251]
    assert check(moved, classify) == list(keys)
    assert check(moved, lambda x: -x) == list(keys)
    uneven = (1,) * 1297 + (2,) * 1802 + (1,) * 237 + (2,) * 749 + (3,) * 1199
    assert check(uneven, lambda x: None if x == 1 else False) == [1, 2, 3]

    runs = tuple(i % 5 for i, size in enumerate((1, 17, 800, 27, 533, 2, 1301))
                 for _ in range(size))
    cold = tuple(range(8000, 10003))
    check(cold + runs + cold[::-1] + runs[::-1], classify)
    check(runs + cold + runs + cold[::-1], lambda x: x % 2 == 0)
    check(tuple(str(x) for x in cold) + ("oak", "elm", "oak") * 500, classify)
    check((b"", b"a", b"ab", b"\x00\xff") * 400, classify)
    check(tuple(bytes((x % 8,)) for x in runs), lambda x: None if x[0] else False)

    modulus = hash_info.modulus
    collision = (-1, -2, 0, modulus, -modulus, 2 * modulus, -(1 << 160))
    check(collision * 127, lambda x: x * x - x)
    # Each block introduces 256 keys. The carry table must eventually shrink.
    wide = tuple(b * 256 + i % 256 for b in range(20) for i in range(512))
    check(wide + wide[:513] + wide[-179:], classify)

    for values in ((-9,), (-9,) * 100, keys + (-9,), keys + (-9, False),
                   (1, 2) * 300 + (-9, 3, 4) * 80, (9,) * 500 + (-9,) * 30):
        errors(values)


if __name__ == "__main__":
    main()
