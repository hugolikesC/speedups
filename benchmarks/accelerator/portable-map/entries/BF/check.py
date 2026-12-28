"""Deterministic checks for ordering, type isolation, lookup and failure paths."""

import candidate


def convert(x):
    if type(x) is bytes:
        return x[::-1]
    if type(x) is str:
        return x.upper()
    if x == 0:
        return None
    if x == -1:
        return False
    return x + 2


def compare(items):
    seen = []

    def logged(x):
        seen.append(x)
        return convert(x)

    expected = tuple(map(convert, items))
    actual = candidate.run(logged, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b
    assert tuple(dict.fromkeys(seen)) == tuple(dict.fromkeys(items))
    calls = iter(items)
    assert all(any(x == arg for arg in calls) for x in seen)
    return tuple(seen)


def forbidden(*args):
    raise AssertionError("unexpected comparison or hash")


class HostileType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Hostile(metaclass=HostileType):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


class Wrapped(int, metaclass=HostileType):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


def direct_only(items):
    seen = []

    def logged(x):
        seen.append(x)
        return None

    result = candidate.run(logged, items)
    assert type(result) is tuple and result == (None,) * len(items)
    assert len(seen) == len(items) and all(a is b for a, b in zip(items, seen))


def errors():
    for items in ((7,), (7,) * 50, tuple(range(48)), (2, 7, 3) * 40,
                  (1, 4) * 1024 + (1, 7, 1) * 30, (True, 2, 7) * 40):
        for exc in (StopIteration, KeyError, ArithmeticError):
            seen = []

            def fail(x):
                seen.append(x)
                if x == 7:
                    raise exc("stop")
                return None

            try:
                candidate.run(fail, items)
            except Exception as error:
                assert type(error) is (RuntimeError if exc is StopIteration else exc)
            else:
                raise AssertionError("missing error")
            assert seen[-1] == 7 and seen.count(7) == 1


def main():
    assert candidate.run(convert, (3, 0, -1, -2, 3)) == (5, None, False, 0, 5)
    compare(())
    compare((0, -1, -2, 3, -2, -(1 << 202)) * 120)
    compare(("cafe", "café", "", "trail", "path") * 930)
    compare((b"",) * 8193)
    octets = tuple(bytes((i,)) for i in range(256))
    repeated = octets * 36 + (b"!",)
    assert compare(repeated) == octets
    assert candidate.run(len, repeated) == (1,) * len(repeated)

    fresh = tuple(i.to_bytes(2, "little") for i in range(5200))
    compare(fresh + repeated)
    compare(repeated + fresh)
    row = tuple(range(2048))
    assert compare(row + row[::-1] + row[:1]) == row
    compare(row + (0, 4000) * 1024 + (4000, 4001) * 1024 + (4002,))
    compare(tuple(range(10001)))
    for n in (23, 24, 25, 4095, 4096, 4097, 6145):
        compare(tuple(x % 7 for x in range(n)))

    for group in ((True, False), (1, True, 1), (3.0, 3.0), (b"x", "x"),
                  (1, 1.0), ({},), (Hostile(),), (Wrapped(1),)):
        direct_only(group * 40)
        direct_only((1,) * 9000 + group)
    errors()


if __name__ == "__main__":
    main()
