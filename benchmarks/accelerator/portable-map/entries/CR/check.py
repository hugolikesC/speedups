"""Check values, first visits, unsafe inputs and callback failures."""

import sys

from candidate import run


def score(x):
    if x == 0:
        return None
    if x == 1:
        return False
    return x * (x - 2)


def compare(function, items):
    calls = []

    def visit(x):
        calls.append(x)
        return function(x)

    wanted = tuple(function(x) for x in items)
    actual = run(visit, items)
    assert type(actual) is tuple and len(actual) == len(wanted)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, wanted))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    for key in calls:
        assert any(x == key for x in remaining)
    return calls


def forbidden(*args):
    raise AssertionError("unsafe key operation")


class HostileType(type):
    __eq__ = __hash__ = forbidden


class Hostile(metaclass=HostileType):
    __eq__ = __lt__ = __hash__ = __bool__ = forbidden


class SpecialInt(int):
    __eq__ = __lt__ = __hash__ = forbidden


def require_direct(items):
    calls = []

    def accept(x):
        calls.append(x)
        return False

    result = run(accept, items)
    assert type(result) is tuple and len(result) == len(items)
    assert all(x is False for x in result)
    assert len(calls) == len(items) and all(x is y for x, y in zip(calls, items))


def failures(items, bad):
    for error in (StopIteration, KeyError, ValueError):
        calls = []

        def broken(x):
            calls.append(x)
            if x == bad:
                raise error("fixture")
            return x

        try:
            run(broken, items)
        except Exception as caught:
            assert type(caught) is (RuntimeError if error is StopIteration else error)
        else:
            raise AssertionError("missing callback exception")
        assert calls[-1] == bad
        assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items[:items.index(bad) + 1]))


def check():
    assert run(score, ()) == ()
    assert run(score, (4,)) == (8,)
    assert run(score, (0, 1, 2, -3, 4, 1)) == (None, False, 0, 15, 8, False)
    for size in (0, 1, 15, 16, 17, 4095, 4096, 4097):
        compare(score, tuple(range(size)))
        compare(score, tuple(i % 11 for i in range(size)))
    p = sys.hash_info.modulus
    compare(score, (0, 1, 2, p, -p, 2*p, 1 << 128) * 700)
    compare(str.upper, ('rack', 'bay', 'lane', 'rack') * 2300)
    compare(bytes.lower, (b'RED', b'Blue', b'GREEN') * 2500)

    # Opposite transitions, a late miss after a long hit prefix and a tail.
    cold = tuple(range(6144))
    hot = (0, 1, 2, 3) * 512
    late = hot[:-1] + (-1,)
    compare(score, cold + hot * 4 + late + (0,))
    compare(score, hot * 4 + late + cold)
    compare(score, cold + (-9,) * 8193)
    # An entirely distinct block can still supply every answer in the next.
    block = tuple(range(2048))
    calls = compare(score, block + block[::-1] + block + (1,))
    assert calls == list(block)

    for tail in (True, 1.0, SpecialInt(1), Hostile(), {}, '1', b'1'):
        require_direct((1,) * 9000 + (tail,))
    for value in (True, 1.5, SpecialInt(5), Hostile(), {}, []):
        require_direct((value,) * 48)
    require_direct((True, 1, 1.0, False, 0) * 12)
    failures((2, 3, 4), 3)
    failures(tuple(range(100)), 99)
    failures(hot, 2)
    failures(cold, 4000)
    failures(hot * 3 + late + hot, -1)
    failures(block + (3, -1, 6) * 900, -1)

    saved = run(score, hot)
    assert run(lambda x: x + 12, hot) == (12, 13, 14, 15) * 512
    assert saved == (None, False, 0, 3) * 512
    assert compare(score, hot) == [0, 1, 2, 3]


if __name__ == '__main__':
    check()
    print('All map checks passed.')
