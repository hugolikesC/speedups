"""Check values, exact types, callback order, fallback and errors."""

from sys import hash_info

import candidate


def classify(value):
    kind = type(value)
    if kind is int:
        return (None, False, 0, True, value * 3)[value % 5]
    if kind is bytes:
        return value[::-1]
    if kind is str:
        return value.upper()
    if kind is bool:
        return "flag"
    if kind is float:
        return "float"
    return "other"


def compare(items, fallback=False):
    calls = []

    def tracked(value):
        calls.append(value)
        return classify(value)

    expected = tuple(map(classify, items))
    actual = candidate.run(tracked, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b
    if fallback:
        assert len(calls) == len(items)
        assert all(a is b for a, b in zip(calls, items))
    else:
        assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
        positions = iter(items)
        for value in calls:
            assert value in positions
    return calls


def forbidden(*args):
    raise AssertionError("unwanted input operation")


class HostileType(type):
    __eq__ = __hash__ = forbidden


class Hostile(metaclass=HostileType):
    __eq__ = __lt__ = __hash__ = __bool__ = forbidden


class SpecialInt(int):
    __eq__ = __lt__ = __hash__ = forbidden


def check_fallback():
    for item in (True, 1.0, {}, [], Hostile(), SpecialInt(1)):
        compare((1,) * 8200 + (item,), fallback=True)
        compare((item,) * 128, fallback=True)
    compare((True, 1, 1.0, False, 0, -0.0) * 70, fallback=True)
    compare(("a",) * 4096 + (b"a",), fallback=True)
    compare((b"a",) * 256 + ("a",), fallback=True)


def check_errors():
    for items in ((0, 1, 2), (1,) * 150, (0,) * 128 + (1, True),
                  tuple(range(101)), (0, 2) * 1024 + (2, 1) * 1024):
        for error in (ValueError("bad"), KeyError(1), StopIteration("stop")):
            calls = []

            def fail(value):
                calls.append(value)
                if value == 1:
                    raise error
                return None

            try:
                candidate.run(fail, items)
            except RuntimeError as caught:
                assert type(error) is StopIteration and caught.__cause__ is error
            except (ValueError, KeyError) as caught:
                assert caught is error
            else:
                raise AssertionError("missing callback error")
            assert calls.count(1) == 1 and calls[-1] == 1


def main():
    assert candidate.run(classify, (4, 0, 1, 4)) == (12, None, False, 12)
    compare(())
    compare((3,))
    compare((-1, -2, 0, 1, 2, 3, 4))
    assert compare((6,) * 10000) == [6]
    period = tuple((i << 84) + 9 for i in range(23))
    repeated = period * 500
    distinct = tuple(range(10000))
    assert compare(repeated) == list(period)
    compare(distinct + repeated)
    compare(repeated + distinct)
    compare(distinct + repeated + distinct)
    block = tuple(str(x) for x in range(2048))
    compare(block * 5 + block[:513])
    compare(("red", "blue", "red", "green") * 1300)
    compare(tuple(bytes((i % 71,)) for i in range(8701)))
    collision = hash_info.modulus
    compare(tuple(collision * ((i * i + i // 13) % 31 - 15) for i in range(4100)))
    almost = tuple(range(16)) * 128
    compare(almost + almost[:-1] + (-1,))
    for n in (63, 64, 65, 2047, 2048, 2049, 4095, 4096, 4097):
        compare(tuple((i // 19 + i * i) % 23 for i in range(n)))
    check_fallback()
    check_errors()
    assert candidate.run(lambda x: x + 1, repeated) == tuple(x + 1 for x in repeated)
    assert compare(repeated) == list(period)
    print("All first-batch checks passed.")


if __name__ == "__main__":
    main()
