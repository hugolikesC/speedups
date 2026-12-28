"""Exact results, callback order and failure cases for first-batch mapping."""

import candidate


def _exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for left, right in zip(actual, expected):
            _exact(left, right)
    else:
        assert actual == expected


def _check(items, function):
    expected = tuple(function(x) for x in items)
    calls = []

    def traced(x):
        calls.append(x)
        return function(x)

    _exact(candidate.run(traced, items), expected)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    assert all(x in remaining for x in calls)


def _tag(x):
    if x == -2:
        return None
    if x == -1:
        return False
    if x == 1:
        return True
    return x * 3


def _trap(*args):
    raise AssertionError("unsupported key inspected")


class _Meta(type):
    __hash__ = __eq__ = __ne__ = _trap


class _Opaque(metaclass=_Meta):
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = _trap


class _Number(int):
    __hash__ = __eq__ = __ne__ = __lt__ = _trap


class _Text(str):
    __hash__ = __eq__ = __ne__ = __lt__ = _trap


def _literal(items):
    calls = []

    def classify(x):
        if type(x) is bool:
            return False
        if type(x) is int:
            return 0
        return None

    def traced(x):
        calls.append(x)
        return classify(x)

    _exact(candidate.run(traced, items), tuple(classify(x) for x in items))
    assert len(calls) == len(items)
    assert all(x is y for x, y in zip(calls, items))


def _errors():
    for items in ((9,), (1, 9), (1, 9, 3), tuple(range(128)), (0, 9) * 256,
                  (7000, 9, 10) * 100, (0,) * 1024 + (9,), (9,) * 150 + (True,)):
        for error in (StopIteration("halt"), ValueError("halt")):
            calls = []

            def failing(x):
                calls.append(x)
                if x == 9:
                    raise error
                return None

            try:
                candidate.run(failing, items)
            except RuntimeError:
                assert type(error) is StopIteration
            except ValueError as caught:
                assert caught is error
            else:
                raise AssertionError("failure did not propagate")
            assert calls[-1] == 9 and calls.count(9) == 1


def main():
    _exact(candidate.run(_tag, ()), ())
    _exact(candidate.run(_tag, (1,)), (True,))
    _exact(candidate.run(_tag, (-2, -1)), (None, False))
    _exact(candidate.run(_tag, (0, 2, -1, -2, 1)), (0, 6, False, None, True))

    small = (-512, -1, -2, 0, 1, 511, -511, 8)
    for n in (3, 127, 128, 129, 511, 1023, 1024, 1025):
        _check((small * 129)[:n], _tag)
    unique = tuple(range(9001))
    repeats = small * 1300
    _check(unique + repeats, _tag)
    _check(repeats + unique, _tag)
    _check(tuple(range(1024)) * 3, _tag)
    _check((-1,) * 2305, _tag)
    _check((0, -1, -2, -513, 512, 2**301, -(2**220)) * 267, _tag)
    _check(tuple(10000 + 384 * j + i % 384 for j in range(5) for i in range(1024)), _tag)
    _check(tuple("bench-" + str(i % 29) for i in range(5001)), str.upper)
    _check(("", "café", "café", "灯") * 700, lambda x: (x, len(x)))
    _check((b"lamp", b"", b"bench", b"sign", b"bench") * 603, bytes.upper)
    _check(repeats, lambda x: x - 1)
    _check(repeats, lambda x: x + 1)

    _literal((1, True, False, 0, 1.0, 0.0, "1", b"1") * 50)
    _literal((1,) * 2200 + (True,))
    _literal((float("nan"), -0.0, 0.0) * 100)
    _literal((False, True) * 128)
    _literal(({}, {"value": 3}, []) * 100)
    _literal((_Opaque(),) * 300)
    _literal((4,) * 2050 + (_Opaque(),))
    _literal((_Number(1),) * 135)
    _literal(("same",) * 140 + (_Text("same"),))
    _errors()


if __name__ == "__main__":
    main()
