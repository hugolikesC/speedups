"""Check values, exact types, callback order, failures and job isolation."""

from candidate import run


def compare(items, function):
    calls = []

    def logged(value):
        calls.append(value)
        return function(value)

    actual = run(logged, items)
    expected = tuple(map(function, items))
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))
    # Calls must be an ordered subsequence with every first key represented.
    remaining = iter(items)
    assert all(any(x == called for x in remaining) for called in calls)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    return calls


def traffic():
    assert run(abs, ()) == ()
    assert run(lambda x: x * x + 1, (3, -4, 3, 0)) == (10, 17, 10, 1)
    labels = (None, False, 0, True, 1, (3, 4))
    for n in (1, 63, 64, 65, 1023, 1024, 1025, 2049):
        compare(tuple(i % 6 for i in range(n)), labels.__getitem__)

    unique = tuple(range(11017))
    bursts = tuple(-k for k, length in enumerate((3, 2050, 17, 923, 1600, 1, 91), 1)
                   for _ in range(length))
    for items in (unique, unique + bursts, bursts + unique,
                  unique[:3141] + bursts + unique[3141:], unique + (-7,) * 316):
        calls = compare(items, lambda x: x * 11 - 7)
        if len(items) > len(unique):
            assert len(calls) < len(items)

    cycle = tuple(range(1024))
    assert compare(cycle * 3, abs) == list(cycle)
    compare(tuple(i // 2 for i in range(13501)), lambda x: (x, -x))
    compare((-1, -2, 1 << 203, -1 << 204, -1, 1) * 300, lambda x: x + 5)
    text = tuple("bin-%03d" % ((i // 7) % 52) for i in range(4201))
    compare(text, lambda x: x.upper())
    compare(tuple(t.encode("ascii") for t in text), lambda b: b[::-1])
    compare((b"x",) * 1024 + (b"y",) * 1024 + (b"x",), lambda b: b == b"y")


def forbidden(*args):
    raise AssertionError("unsupported item inspected")


class StrictMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=StrictMeta):
    __eq__ = __ne__ = __hash__ = __lt__ = __bool__ = forbidden


class SpecialInt(int):
    __eq__ = __ne__ = __hash__ = forbidden


def fallback():
    marker = Opaque()
    for items in ((0, False, 1, True) * 100, (True, False) * 80, (1.5,) * 100,
                  (marker,) * 128, (SpecialInt(2),) * 80, ({}, [], marker) * 40,
                  (1,) * 9000 + (marker,), (2,) * 256 + (SpecialInt(2),),
                  (b"x",) * 1024 + ("x",), ("z", 4, 4.0, False) * 80):
        calls = []

        def record(x):
            calls.append(x)
            return type(x).__name__

        result = run(record, items)
        assert type(result) is tuple and result == tuple(type(x).__name__ for x in items)
        assert len(calls) == len(items) and all(a is b for a, b in zip(calls, items))


def failures():
    for items in ((0, 1, 7, 8), (7,) * 2000, tuple(range(2048)),
                  (3,) * 1024 + (7,) * 1024, (1, 2) * 512 + (1, 7, 3, 2) * 256,
                  (2, 3) * 128 + (7, False)):
        for error in (StopIteration(), KeyError(7), ValueError("seven")):
            calls = []

            def fail(x):
                calls.append(x)
                if x == 7:
                    raise error
                return x

            try:
                run(fail, items)
            except RuntimeError:
                assert type(error) is StopIteration
            except (KeyError, ValueError) as raised:
                assert raised is error
            else:
                raise AssertionError("missing exception")
            assert calls[-1] == 7 and calls.count(7) == 1


def isolated():
    items = (1, 2, 3) * 1000
    calls = []

    def triple(x):
        calls.append(x)
        return 3 * x

    first = run(triple, items)
    assert run(triple, items) == first and calls == [1, 2, 3] * 2
    assert run(abs, items) == items
    assert first == (3, 6, 9) * 1000


if __name__ == "__main__":
    traffic()
    fallback()
    failures()
    isolated()
    print("Map checks passed")
