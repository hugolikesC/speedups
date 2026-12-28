"""Deterministic checks for result types, call order and failure handling."""

import candidate


def _same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            _same(a, b)
    else:
        assert actual == expected


def _label(x):
    if x < 0:
        return None
    if x == 0:
        return False
    return x % 5


def _check(items, transform):
    expected = tuple(transform(x) for x in items)
    calls = []

    def observe(x):
        calls.append(x)
        return transform(x)

    _same(candidate.run(observe, items), expected)
    positions = iter(items)
    assert all(x in positions for x in calls)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))


def _forbidden(*args):
    raise AssertionError("unexpected key operation")


class _HostileMeta(type):
    __hash__ = __eq__ = __ne__ = _forbidden


class _Hostile(metaclass=_HostileMeta):
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = _forbidden


class _Text(str):
    __hash__ = __eq__ = __ne__ = __lt__ = _forbidden


def _fallback(items):
    calls = []

    def value(x):
        if type(x) is int or type(x) is bool:
            return x
        if type(x) is float:
            return x.hex()
        return None

    def observe(x):
        calls.append(x)
        return value(x)

    result = candidate.run(observe, items)
    assert len(calls) == len(items)
    assert all(x is y for x, y in zip(calls, items))
    _same(result, tuple(value(x) for x in items))


def _errors(items, bad):
    for error in (StopIteration("end"), ValueError("bad item")):
        calls = []

        def operation(x):
            calls.append(x)
            if x == bad:
                raise error
            return x

        try:
            candidate.run(operation, items)
        except RuntimeError:
            assert type(error) is StopIteration
        except ValueError as caught:
            assert caught is error
        else:
            raise AssertionError("missing callback failure")
        assert calls[-1] == bad and calls.count(bad) == 1


def main():
    _same(candidate.run(_label, ()), ())
    _same(candidate.run(_label, (7, -2, 0, 5, 7)), (2, None, False, 0, 2))
    _check((7,) * 1024, _label)
    _check((7,) + (-1,) + (7,) * 1022, _label)
    _check((-1, -2, 0, 5, 1 << 190) * 90, _label)

    distinct = tuple(range(3400))
    repeating = tuple(i % 137 for i in range(5300))
    for items in (distinct + repeating, repeating + distinct,
                  distinct + repeating + distinct[::-1]):
        _check(items, _label)
    # Force several full blocks of distinct arrivals plus local repeats.
    churn = tuple(b * 900 + i % 900 for b in range(10) for i in range(1024))
    _check(churn + churn[:125], _label)
    text = tuple("panel " + str(i % 47) for i in range(2250))
    _check(text, lambda x: (x.upper(), len(x)))
    _check(tuple(x.encode() for x in text), lambda x: x[::-1])
    _check(tuple("x" * 300 + str(i) for i in range(1050)), len)

    opaque = _Hostile()
    for x in (True, -0.0, {}, opaque, _Text("panel")):
        _fallback((x,) * 130)
        _fallback((1,) * 2110 + (x,))
    _fallback((1, True, 1.0, False, 0, 0.0, -0.0, {}, opaque) * 40)
    _fallback(text + (_Text("panel 1"),))
    _fallback(text + (b"panel 1",))
    _fallback((b"a",) * 2048 + ("a",))

    _errors((1,), 1)
    _errors(tuple(range(1330)), 1329)
    _errors((2,) * 150, 2)
    _errors((1, 2, 3) * 400, 3)
    _errors(tuple(range(1024)) + (-1,) * 220, -1)

    seen = []

    def remember(x):
        seen.append(x)
        return _label(x)

    batch = (0, 5, -1) * 70
    for _ in range(2):
        seen.clear()
        _same(candidate.run(remember, batch), (False, 0, None) * 70)
        assert seen == [0, 5, -1]
    _same(candidate.run(abs, batch), (0, 5, 1) * 70)


if __name__ == "__main__":
    main()
