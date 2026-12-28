"""Deterministic differential and callback contract checks."""

from collections import Counter

import candidate


def _forbidden(*args):
    raise AssertionError("unsupported key or its class was inspected")


class _Meta(type):
    __eq__ = __ne__ = __hash__ = __bool__ = _forbidden


class _Object(metaclass=_Meta):
    __eq__ = __ne__ = __hash__ = __lt__ = __bool__ = __getattribute__ = _forbidden


class _Number(int):
    __eq__ = __ne__ = __hash__ = __lt__ = _forbidden


class _Text(str):
    __eq__ = __ne__ = __hash__ = __lt__ = _forbidden


class _Data(bytes):
    __eq__ = __ne__ = __hash__ = __lt__ = _forbidden


def _project(x):
    size = x if type(x) is int else len(x)
    if size == 0:
        return None
    if size == 1:
        return False
    if size == 2:
        return 0
    return x * 3 if type(x) is int else x[::-1]


def _exact(result, expected):
    assert type(result) is tuple and len(result) == len(expected)
    for value, target in zip(result, expected):
        assert type(value) is type(target) and value == target


def _eligible(items, reuse=False):
    expected = tuple(map(_project, items))
    calls = []

    def observe(x):
        calls.append(x)
        return _project(x)

    # Reuse the callable, but each job must have a fresh lookup.
    for _ in range(2):
        calls.clear()
        _exact(candidate.run(observe, items), expected)
        assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
        assert not (Counter(calls) - Counter(items))
        available = iter(items)
        assert all(x in available for x in calls)
        if reuse:
            assert len(calls) < len(items)


def _unsupported(items):
    calls = []

    def observe(x):
        calls.append(x)
        return False if type(x) is bool else None

    expected = tuple(False if type(x) is bool else None for x in items)
    _exact(candidate.run(observe, items), expected)
    assert len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))


def _errors(items):
    for fault in (ArithmeticError("bad input"), KeyError(7), StopIteration("early")):
        calls = []

        def fail(x):
            calls.append(x)
            if x == -7:
                raise fault
            return None

        try:
            candidate.run(fail, items)
        except Exception as error:
            if type(fault) is StopIteration:
                assert type(error) is RuntimeError
            else:
                assert error is fault
        else:
            raise AssertionError("missing error")
        assert calls[-1] == -7 and calls.count(-7) == 1 and -8 not in calls


def main():
    _exact(candidate.run(_project, (3, 1, 2, 1, 0)), (9, False, 0, False, None))
    _eligible(())
    _eligible((0,))
    _eligible((b"", b"a", b"abc"))
    _eligible((1,) * 513, True)
    _eligible((-1, -2, 0, 1, 2, 1 << 180, -(1 << 235)) * 125, True)
    unique = tuple(range(5000))
    hot = (3,) * 487 + (1, 2, 0, -1) * 853 + (4,) * 179
    _eligible(unique + hot + unique, True)
    _eligible(hot + unique + hot, True)
    _eligible(tuple(i for i in range(4600) for _ in range(2)) + (0, 3, 2, 1) * 90, True)
    text = tuple(str(i) for i in range(879)) + ("", "b", "ab", "snow", "café" * 23) * 371
    text += ("tile" * 64,) * 795 + tuple(str(i) for i in range(1067))
    _eligible(text, True)
    _eligible(tuple(s.encode() for s in reversed(text)), True)
    for n in (31, 32, 33, 255, 256, 257, 511, 512, 513):
        _eligible(tuple(range(n)))
        _eligible(tuple(i % 3 for i in range(n)))

    for x in (False, True, 1.0, -0.0, {}, [], _Object(), _Number(1), _Text("x"), _Data(b"x")):
        _unsupported((x,) * 65)
        _unsupported((1,) * 1031 + (x,) + (1,) * 7)
    _unsupported((1, True, 1.0) * 42)
    _unsupported(("text",) * 84 + (b"text",))
    _unsupported((b"abc",) * 41 + ("abc",) + (b"abc",) * 41)

    _errors((1, -7, -8))
    _errors((-7,) * 512)
    _errors((3, 4, 0, 1) * 90 + (-7, -8) + (2,) * 202)
    _errors(tuple(range(256)) + (-7,) * 256 + (-8,))
    _errors(tuple(range(433)) + (-7, -8))
    print("PASS direct, repeated regions, type gates, cache isolation and callback errors")


if __name__ == "__main__":
    main()
