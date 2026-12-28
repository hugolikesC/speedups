"""Independent synthetic checks for the first-batch map."""

import candidate


def _fail(*args):
    raise AssertionError("unexpected key operation")


class _Meta(type):
    __eq__ = __ne__ = __hash__ = __lt__ = _fail


class _Hostile(metaclass=_Meta):
    __eq__ = __ne__ = __hash__ = __lt__ = __bool__ = _fail


class _Number(int):
    __eq__ = __ne__ = __hash__ = __lt__ = _fail


def _exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            _exact(a, b)
    else:
        assert actual == expected


def _convert(x):
    if x == -1:
        return False
    if x == -2:
        return None
    return (x, x + 1, x < 0)


def _replay(items):
    calls = []

    def convert(x):
        calls.append(x)
        return _convert(x)

    result = candidate.run(convert, items)
    _exact(result, tuple(map(_convert, items)))
    # Calls must form an ordered subsequence and first visits must agree.
    remaining = iter(items)
    assert all(x in remaining for x in calls)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))


def _fallback(items):
    calls = []

    def remember(x):
        calls.append(x)
        return False

    result = candidate.run(remember, items)
    _exact(result, (False,) * len(items))
    assert len(calls) == len(items)
    assert all(x is y for x, y in zip(calls, items))


def _exceptions(items, trigger):
    for error in (ValueError, KeyError, StopIteration):
        calls = []

        def fail_at(x):
            calls.append(x)
            if x == trigger:
                raise error("deliberate failure")
            return x

        try:
            candidate.run(fail_at, items)
        except Exception as exc:
            assert type(exc) is (RuntimeError if error is StopIteration else error)
            assert calls[-1] == trigger and trigger not in calls[:-1]
        else:
            raise AssertionError("callback exception was lost")


def main():
    _exact(candidate.run(_fail, ()), ())
    _exact(candidate.run(_convert, (-1, -2, 3)), (False, None, (3, 4, False)))
    calls = []

    def mark(x):
        calls.append(x)
        return None

    for _ in range(2):
        calls.clear()
        _exact(candidate.run(mark, (3, 7, 3, 1) * 50), (None,) * 200)
        assert calls == [3, 7, 1]
    _exact(candidate.run(len, (b"a", b"xyz") * 40), (1, 3) * 40)
    text = ("red", "blue", "red", "green") * 50
    _exact(candidate.run(str.upper, text), ("RED", "BLUE", "RED", "GREEN") * 50)
    _exact(candidate.run(len, text), (3, 4, 3, 5) * 50)
    _replay((-1, -2, 0, 1 << 220, -(1 << 221)) * 74)
    _replay((91,) * 8300)
    _replay(tuple(range(389)) * 7)
    _replay(tuple(range(4096)))
    _replay(tuple(range(4097)))
    cold = tuple(range(5000))
    repeated = tuple(range(-21, 3)) * 215
    _replay(cold + repeated)
    _replay(repeated + cold)
    _replay(tuple(range(1600)) * 4 + tuple(range(900, 2400)) * 3)
    _replay(tuple(range(1024)) * 2 + (0, 1, 2, -1) * 1024)

    for items in (
        (True, False) * 60, (1.0, -0.0, 0.0) * 80,
        (_Hostile(),) * 80, (_Number(4),) * 80, ({"k": 1}, [0]) * 24,
        (0, 0, 1, True, 1.0, None, b"x", "x") * 17,
        (0,) * 9000 + (_Hostile(),), ("same",) * 512 + (_Number(4),),
        (b"q",) * 500 + ("q",), (1,) * 1024 + (True,),
    ):
        _fallback(items)

    _exceptions((0, 1, 2), 2)
    _exceptions((14,) * 512, 14)
    _exceptions((0, 1, 2, 3) * 12, 2)
    _exceptions(tuple(range(4500)), 2500)
    _exceptions((0, 1) * 1024 + (0, 1, 3) * 900, 3)
    _replay((0, 1, 2, 3) * 12)


if __name__ == "__main__":
    main()
