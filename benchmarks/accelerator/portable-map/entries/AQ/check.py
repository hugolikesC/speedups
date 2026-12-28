"""Value, callback order, fallback and error checks for the block map."""

from candidate import run


def forbidden(*args):
    raise AssertionError("unsupported key operation")


class HostileType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Hostile(metaclass=HostileType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class SpecialInt(int):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def transform(x):
    if x < 0:
        return False
    if x == 0:
        return None
    return x - 1


def supported(function, items):
    expected = tuple(map(function, items))
    called = []

    def record(item):
        called.append(item)
        return function(item)

    actual = run(record, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want

    # First occurrences retain order. Later calls must still correspond
    # to distinct input positions in increasing order.
    assert tuple(dict.fromkeys(called)) == tuple(dict.fromkeys(items))
    tail = iter(items)
    for item in called:
        assert item in tail
    return tuple(called)


def fallback(items):
    called = []

    def record(item):
        called.append(item)
        return None

    actual = run(record, items)
    assert type(actual) is tuple and actual == (None,) * len(items)
    assert len(called) == len(items)
    assert all(x is y for x, y in zip(called, items))


def errors(prefix):
    for error in (KeyError("missing"), ValueError("invalid"), StopIteration()):
        calls = []

        def reject(x):
            calls.append(x)
            if x == -1:
                raise error
            return x

        try:
            run(reject, prefix + (-1, -2))
        except Exception as caught:
            if isinstance(error, StopIteration):
                assert isinstance(caught, RuntimeError)
            else:
                assert caught is error
        else:
            raise AssertionError("missing callback error")
        assert calls[-1] == -1 and -2 not in calls


def main():
    assert run(transform, ()) == ()
    assert run(transform, (-5, 0, 3, 1, 0)) == (False, None, 2, 0, None)
    for n in (1, 63, 64, 65, 1023, 1024, 1025):
        supported(transform, tuple(i % 13 - 4 for i in range(n)))

    first = tuple(range(1024))
    rotated = first[193:] + first[:193]
    job = first + first[::-1] + rotated + rotated
    assert supported(transform, job) == first
    assert supported(transform, job) == first
    supported(lambda x: -x, job)

    unique = tuple(range(3600))
    repeated = tuple(i % 31 - 4 for i in range(6100))
    supported(transform, unique + repeated)
    supported(transform, repeated + unique)
    supported(transform, tuple(i // 2 for i in range(12288)))
    supported(transform, (-1, -2, 0, 1, 2**280, -(2**250)) * 400)
    words = tuple("Shelf " + str(i % 37) for i in range(3001))
    supported(str.upper, words)
    supported(bytes.lower, tuple(word.encode("ascii") for word in words))

    hostile = Hostile()
    for items in ((True, False) * 90, (True, 1, 0, False) * 70,
                  (0.0, -0.0) * 60, (b"row", "row") * 75,
                  (hostile, Hostile()) * 150, ({}, []) * 90,
                  (SpecialInt(2), SpecialInt(3)) * 60,
                  (7,) * 9000 + (hostile,), (9,) * 600 + (True,)):
        fallback(items)
    for prefix in ((1, 2), tuple(range(100)), (1, 3) * 61,
                   (1, 3) * 512 + (3, 1) * 90, (True,) * 150):
        errors(prefix)
    print("PASS")


if __name__ == "__main__":
    main()
