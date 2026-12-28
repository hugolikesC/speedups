"""Deterministic checks of values, callback order and the direct fallback."""

import sys

from candidate import run


def forbid(*args):
    raise AssertionError('unsupported input was compared or hashed')


class StrictMeta(type):
    __eq__ = __ne__ = __lt__ = __hash__ = forbid


class Token(metaclass=StrictMeta):
    __eq__ = __ne__ = __lt__ = __hash__ = forbid


class Code(int):
    __eq__ = __ne__ = __lt__ = __hash__ = forbid


def direct_only(items):
    calls = []

    def report(x):
        calls.append(x)
        return None

    result = run(report, items)
    assert type(result) is tuple and result == (None,) * len(items)
    assert len(calls) == len(items)
    assert all(x is y for x, y in zip(calls, items))


def compare(function, items):
    expected = tuple(map(function, items))
    calls = []

    def recorded(x):
        calls.append(x)
        return function(x)

    result = run(recorded, items)
    assert type(result) is tuple and result == expected
    assert all(type(x) is type(y) for x, y in zip(result, expected))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    # Each call must match a later occurrence than the preceding call.
    remaining = iter(items)
    assert all(x in remaining for x in calls)
    return calls


def errors(items, bad, exception):
    seen = []

    def fail(x):
        seen.append(x)
        if x == bad:
            raise exception('broken fixture')
        return x

    try:
        run(fail, items)
    except Exception as error:
        required = RuntimeError if exception is StopIteration else exception
        assert type(error) is required
    else:
        raise AssertionError('callback error suppressed')
    assert seen[-1] == bad and seen.count(bad) == 1


def main():
    assert run(len, ()) == ()
    assert run(len, (b'court', b'', b'court', b'oval')) == (5, 0, 5, 4)
    labels = (b'court', b'', b'oval', b'court') * 32

    def classify(x):
        if x == b'court':
            return None
        if not x:
            return False
        return 0

    for _ in range(2):
        calls = compare(classify, labels)
        assert calls == [b'court', b'', b'oval']
    assert run(len, labels) == (5, 0, 4, 5) * 32
    copies = tuple(bytes(bytearray(b'painted sign')) for _ in range(5000))
    assert compare(len, copies) == [b'painted sign']

    distinct = tuple(b'stand-%d' % i for i in range(6144))
    repeated = tuple(b'gate-%d' % (i % 32) for i in range(6144))
    compare(bytes.upper, distinct + repeated)
    compare(len, repeated + distinct)
    compare(str.upper, ('north', 'west', '', 'east') * 2400)
    compare(lambda x: x * 3, tuple(i * sys.hash_info.modulus for i in range(-16, 17)) * 8)
    page = tuple(range(2048))
    overlap = tuple(range(2047, 4095))
    changed = page[:-1] + (-1,)
    compare(lambda x: (x, -x), page + overlap + changed + changed[::-1] + page)

    for unsupported in ((True, False), (1, True), (0.0, -0.0), (1, 1.0),
                        (Token(),), (Code(7),), ({}, []), (b'x', 'x')):
        direct_only(unsupported * 20)
        direct_only((1,) * 8200 + unsupported)
    direct_only((b'a',) * 4096 + (Token(),))

    for exception in (StopIteration, KeyError, ValueError):
        errors((1, 2, 3), 3, exception)
        errors((5,) * 20, 5, exception)
        errors((1, 3, 1, 4) * 20, 3, exception)
        errors(page + page[::-1] + (0, -1, 2), -1, exception)
    print('Portable map checks passed.')


if __name__ == '__main__':
    main()
