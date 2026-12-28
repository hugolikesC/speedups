"""Independent value, order, type and failure checks."""

from sys import hash_info

from candidate import run


def transform(x):
    if type(x) is int:
        if x == 0:
            return None
        if x == 1:
            return False
        return x * x - 4
    return x[::-1]


def check(items):
    expected = tuple(map(transform, items))
    seen = []

    def observed(value):
        seen.append(value)
        return transform(value)

    actual = run(observed, items)
    assert type(actual) is tuple and actual == expected
    assert all(type(a) is type(b) for a, b in zip(actual, expected))
    assert tuple(dict.fromkeys(seen)) == tuple(dict.fromkeys(items))
    # Every call can be matched to a separate position, in order.
    remaining = iter(items)
    for value in seen:
        assert any(x == value for x in remaining)


def forbidden(*args):
    raise AssertionError("touched an unsupported input")


class HostileMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Hostile(metaclass=HostileMeta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class Number(int):
    __eq__ = __ne__ = __hash__ = forbidden


class Text(str):
    __eq__ = __ne__ = __hash__ = forbidden


class Blob(bytes):
    __eq__ = __ne__ = __hash__ = forbidden


def check_direct(items):
    calls = []

    def inspect_kind(x):
        calls.append(x)
        return type(x) is bool

    answer = run(inspect_kind, items)
    assert type(answer) is tuple and answer == tuple(type(x) is bool for x in items)
    assert len(calls) == len(items)
    assert all(x is y for x, y in zip(calls, items))


def errors(items):
    for exc in (StopIteration, KeyError, ValueError, RuntimeError):
        failure = exc("test")
        visited = []

        def convert(x):
            visited.append(x)
            if x == -999:
                raise failure
            return x

        try:
            run(convert, items)
        except Exception as caught:
            if exc is StopIteration:
                assert type(caught) is RuntimeError
            else:
                assert caught is failure
        else:
            raise AssertionError("unreported callback failure")
        assert visited[-1] == -999 and visited.count(-999) == 1


def main():
    assert run(divmod_four, ()) == ()
    assert run(divmod_four, (5, 3, 5, -2)) == ((1, 1), (0, 3), (1, 1), (-1, 2))
    check((0, 1, 2) * 250)
    for n in (1, 63, 64, 65, 1023, 1024, 1025, 2048, 2049):
        check(tuple(range(n)))
        check((0,) * n)
        check(tuple(str(i % 11) for i in range(n)))
        check(tuple(bytes((i % 7, 0, 255)) for i in range(n)))

    bursts = tuple(i for i, length in enumerate((71, 1499, 1, 823, 202, 3733))
                   for _ in range(length))
    varied = tuple(range(3072))
    check(varied + bursts)
    check(bursts + varied)
    check(varied + bursts + varied)
    check(tuple(range(1024)) * 9 + (5,))
    check(tuple(i for i in range(4700) for _ in range(3)) + (1, 2, 0) * 500)
    check(('lamp',) * 1035 + ('棚',) * 31 + ('á', 'a', 'á') * 87)
    check((b'a',) * 400 + (b'',) * 2200 + (b'c', b'b') * 80)
    p = hash_info.modulus
    check((1, 1 + p, 1 + 2 * p, -1, -2, 1 << 250) * 350)

    for x in (False, 1.0, Hostile(), {}, [], Number(0), Text('x'), Blob(b'x')):
        check_direct((x,) * 128)
        check_direct((0,) * 9000 + (x,))
    check_direct(('x',) * 200 + (Text('x'),))
    check_direct((b'x',) * 200 + (Blob(b'x'),))
    check_direct((0, 1, 1.0, True, b'', '', Hostile(), [], {}) * 100)
    check_direct((1, 1, 1, 1, True) * 250)

    for items in ((-999,), (1, 2, -999), (-999,) * 100,
                  (1, 2) * 80 + (-999,) + (1, 2) * 80,
                  (1,) * 100 + (-999,) * 50 + (2,) * 100,
                  varied + (-999,) + bursts, (True,) * 85 + (-999,),
                  tuple(range(1023)) + (-999,)):
        errors(items)

    calls = []

    def watched(x):
        calls.append(x)
        return False

    for _ in range(2):
        calls.clear()
        assert run(watched, (4, 7) * 500) == (False,) * 1000
        assert calls[:2] == [4, 7]
    print('All checks passed.')


def divmod_four(x):
    return divmod(x, 4)


if __name__ == '__main__':
    main()
