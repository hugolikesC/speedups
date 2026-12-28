"""Deterministic checks of value, type, order and error behavior."""

import sys

from candidate import run


def number(x):
    if x == 0:
        return None
    if x == 1:
        return False
    return x * 3 - 6


def compare(items, operation):
    expected = tuple(operation(x) for x in items)
    calls = []

    def traced(x):
        calls.append(x)
        return operation(x)

    result = run(traced, items)
    assert type(result) is tuple and result == expected
    assert all(type(a) is type(b) for a, b in zip(result, expected))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    positions = iter(items)
    assert all(x in positions for x in calls)
    return calls


def forbidden(*args):
    raise AssertionError("unsupported key inspected")


class GuardType(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Guard(metaclass=GuardType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = __bool__ = forbidden


class CustomInt(int):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class CustomText(str):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def unsupported(items):
    calls = []

    def observe(item):
        calls.append(item)
        if type(item) is int:
            return item
        if type(item) is bool:
            return item
        return None

    result = run(observe, items)
    assert type(result) is tuple and len(result) == len(calls) == len(items)
    for original, seen, value in zip(items, calls, result):
        assert original is seen
        if type(original) is int or type(original) is bool:
            assert type(value) is type(original) and value == original
        else:
            assert value is None


def errors(items, bad):
    for failure in (StopIteration("stop"), KeyError("missing"), ValueError("invalid")):
        seen = []

        def failing(x):
            seen.append(x)
            if x == bad:
                raise failure
            return x

        try:
            run(failing, items)
        except RuntimeError:
            assert type(failure) is StopIteration
        except (KeyError, ValueError) as error:
            assert error is failure
        else:
            raise AssertionError("callback failure lost")
        assert seen[-1] == bad and seen.count(bad) == 1


def main():
    assert run(number, (2, -3, 2, 1, 0)) == (0, -15, 0, False, None)
    compare((), number)
    compare((11,), number)
    tile = (1, 0, 2, -7) * 512
    assert compare(tile, number) == [1, 0, 2, -7]
    assert compare(tile, number) == [1, 0, 2, -7]
    compare(tile, lambda x: x + 2)
    compare(tile + (9,) + tile, number)
    compare((0, 0, 1, 0, 0, 2) * 1300, number)
    compare((2,) * 8301, number)
    compare((-1, -2, 0, sys.hash_info.modulus, 2 * sys.hash_info.modulus) * 113, number)
    distinct = tuple((1 << 180) + (i << 30) for i in range(9103))
    repeated = tuple((i * i + i // 7) % 31 for i in range(10607))
    compare(distinct, number)
    compare(distinct + repeated, number)
    compare(repeated + distinct, number)
    compare(tuple(i // 2 for i in range(18432)), number)
    compare(("Left", "left", "", "café", "图") * 2133, str.upper)
    compare((b"abc", b"ab", b"", b"\xff") * 2403, bytes.hex)
    for value in (True, 1.0, {}, Guard(), CustomInt(1), "1", b"1"):
        unsupported((1,) * 8300 + (value,))
    unsupported((True, False) * 128)
    unsupported((Guard(),) * 129)
    unsupported((CustomInt(1),) * 120)
    unsupported(("tab",) * 1024 + (CustomText("tab"),))
    unsupported((1.0, 2.0) * 100)
    unsupported(({},) * 130)
    errors((3,), 3)
    errors(distinct, distinct[-1])
    errors(tile, 2)
    errors(tile + (12,) * 512, 12)
    errors(tile + distinct, distinct[0])
    errors(distinct + tile, distinct[1])
    print("Passed value, type, traffic, ordering, collision and exception checks.")


if __name__ == "__main__":
    main()
