"""Independent results, callback order, exceptional exits and type safety."""

from candidate import run


def value(x):
    return (None, False, 0, True, b'sign', 'route', (7, 8))[x % 7]


def compare(items, function):
    calls = []

    def observed(x):
        calls.append(x)
        return function(x)

    actual = run(observed, items)
    expected = tuple(function(x) for x in items)
    assert type(actual) is tuple and len(actual) == len(items)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b
    # Calls form a subsequence and first appearances stay in input order.
    positions = iter(items)
    for x in calls:
        assert x in positions
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    return len(calls)


def forbidden(*args):
    raise AssertionError('unexpected key operation')


class StrictType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=StrictType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = __bool__ = forbidden


class Ticket(int):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def fallback(items):
    calls = []

    def observe(item):
        calls.append(item)
        return type(item) is int

    got = run(observe, items)
    assert type(got) is tuple and len(got) == len(items) == len(calls)
    for item, seen, reply in zip(items, calls, got):
        assert seen is item and reply is (type(item) is int)


def mixed():
    opaque = Opaque()
    fallback((opaque,) * 64)
    fallback((True, False) * 128)
    fallback((1, 1.0, True, {}, [], None, 'text', b'text', opaque) * 25)
    fallback((0.0, -0.0, float('nan')) * 100)
    fallback((Ticket(7),) * 80)
    for final in (True, 1.0, {}, Ticket(1), opaque):
        fallback((1,) * 9000 + (final,))
    fallback((b'bay',) * 1024 + ('bay',))
    fallback(('bay',) * 1024 + (opaque,))


def traffic():
    assert run(value, ()) == ()
    assert run(value, (0, 1, 2, 1, 3)) == (None, False, 0, False, True)
    assert run(lambda x: x * 3, (6, -4, 6, 0)) == (18, -12, 18, 0)
    for n in (0, 1, 31, 32, 33, 64, 65, 1023, 1024, 1025):
        compare(tuple(i % 7 for i in range(n)), value)
    cold = tuple(range(5011))
    hot = tuple(8000 + 7 * i % 19 for i in range(7919))
    for job in (cold + hot, hot + cold, cold + hot + cold):
        assert compare(job, value) < len(job)
    compare(tuple('bay-%d' % (i % 13) for i in range(9001)), str.upper)
    compare(tuple(b'bay-%d' % (i % 13) for i in range(9001)), bytes.upper)
    compare((-1, -2, 0, -(1 << 255), 1 << 510) * 257, lambda x: x + 3)
    # More distinct keys than the lookup can retain, with repeats in each block.
    batches = tuple(512 * batch + i % 512 for batch in range(12) for i in range(1024))
    compare(batches + batches[:1024], value)
    # Full block, exact prefix replay and a new key after a cached prefix.
    first = (1, 2) * 512
    second = (1, 2) * 200 + (3, 4, 1, 2) * 156
    compare(first + second + second + second[:67], value)
    compare(first + (1, 2) * 16 + tuple(range(3, 995)), value)
    compare(tuple(i if i < 16 or i >= 1008 or i % 32 == 16 else -5
                  for i in range(1024)), value)
    same = (7,) * 9001
    assert compare(same, value) == 1
    assert run(lambda x: x - 1, same) == (6,) * len(same)
    assert run(lambda x: x + 1, first) == (2, 3) * 512
    assert run(lambda x: -x, first) == (-1, -2) * 512


def errors():
    cases = (((3,), 3), ((3,) * 80, 3), (tuple(range(100)), 99),
             ((1, 2, 3) * 40, 2), ((1, 2) * 512 + (1, 2, 3, 4) * 256, 3),
             (tuple(range(2050)), 1025), ((1, 2) * 528 + tuple(range(3, 995)), 100))
    for items, bad in cases:
        for error in (StopIteration, KeyError, ValueError, RuntimeError):
            failure = error('conversion failed')
            calls = []

            def broken(x):
                calls.append(x)
                if x == bad:
                    raise failure
                return None

            try:
                run(broken, items)
            except Exception as exc:
                if error is StopIteration:
                    assert type(exc) is RuntimeError
                else:
                    assert exc is failure
                assert calls[-1] == bad and calls.count(bad) == 1
            else:
                raise AssertionError('callback failure was lost')


if __name__ == '__main__':
    mixed()
    traffic()
    errors()
    print('OK  ordered results, changing inputs, strict fallback and callback errors')
