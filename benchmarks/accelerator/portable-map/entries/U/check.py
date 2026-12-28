"""Deterministic differential and callback-order checks."""

from candidate import run


def homogeneous(items, transform):
    calls = []

    def record(x):
        calls.append(x)
        return transform(x)

    expected = tuple(map(transform, items))
    result = run(record, items)
    assert type(result) is tuple and len(result) == len(items)
    assert all(type(x) is type(y) and x == y for x, y in zip(result, expected))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    assert all(x in remaining for x in calls)
    return tuple(calls)


def forbidden(*args):
    raise AssertionError("unexpected comparison or hashing")


class HostileType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Hostile(metaclass=HostileType):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden


class Derived(str):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = __len__ = forbidden


def require_direct(items):
    calls = []

    def record(x):
        calls.append(x)
        return False if type(x) is bool else None

    result = run(record, items)
    assert type(result) is tuple and len(result) == len(items)
    assert len(calls) == len(items)
    assert all(x is y for x, y in zip(calls, items))
    assert all(r is (False if type(x) is bool else None) for r, x in zip(result, items))


def failure(items, error):
    calls = []

    def convert(x):
        calls.append(x)
        if x == 17:
            raise error("bad item")
        return x + 4

    try:
        run(convert, items)
    except Exception as exc:
        assert type(exc) is (RuntimeError if error is StopIteration else error)
    else:
        raise AssertionError("callback failure was lost")
    assert calls[-1] == 17 and calls.count(17) == 1


def classify(x):
    if x == -1:
        return None
    if x == -2:
        return False
    return x % 13


def main():
    assert run(str.upper, ("maps", "ink", "maps")) == ("MAPS", "INK", "MAPS")
    assert run(forbidden, ()) == ()
    for size in (1, 95, 96, 511, 512, 513, 1025):
        homogeneous(tuple(range(size)), abs)

    first = tuple(range(512))
    overlap = first + first[::-1] + first[27:] + first[:27]
    assert homogeneous(overlap, abs) == first
    fresh = tuple(range(2000, 6096))
    repeats = (-1, -2, 0, 1 << 180, -(1 << 180), 8, 5) * 703
    homogeneous(fresh + repeats + fresh[::-1], classify)
    homogeneous(repeats + fresh + repeats[::-1], classify)
    churn = tuple(x for i in range(14) for x in
                  (i,) * 8 + tuple(range(600 * i + 30, 600 * i + 534)))
    homogeneous(churn, classify)

    titles = tuple("Collection " + str(i) for i in range(1024))
    notes = ("stack " * 27, "New editions", "Gallery") * 512
    homogeneous(titles + notes + titles, str.swapcase)
    homogeneous(tuple(x.encode("ascii") for x in notes + titles), bytes.lower)
    long_title = "catalogue " * 19
    rare = (long_title,) + titles[:510] + (long_title,)
    assert homogeneous(rare, len) == rare[:-1]

    bad = Hostile()
    for value in (bad, Derived("x"), True, -0.0, {"index": 1}, ["entry"]):
        require_direct((value,) * 121)
        require_direct((1,) * 1500 + (value,))
    require_direct((1, True, 1.0, "1", b"1", bad) * 200)
    require_direct((b"volume",) * 600 + ("volume",))

    for error in (StopIteration, KeyError, ValueError):
        failure((2, 17, 5), error)
        failure(tuple(range(512)), error)
        failure((1, 2, 17, 3) * 99, error)
        failure((1, 2) * 256 + (1, 17, 3, 4) * 128, error)
        failure((5,) * 512 + (17, 3, False), error)

    same = (4, 7) * 1024
    assert run(lambda x: x + 1, same) == (5, 8) * 1024
    assert run(lambda x: x - 1, same) == (3, 6) * 1024


if __name__ == "__main__":
    main()
