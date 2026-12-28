"""Differential and callback-order checks for a single portable batch."""

import candidate


def _forbidden(*args, **kwargs):
    raise AssertionError("an unsupported key was inspected")


class _Meta(type):
    __eq__ = __ne__ = __hash__ = _forbidden


class _Hostile(metaclass=_Meta):
    __eq__ = __ne__ = __lt__ = __hash__ = _forbidden
    __len__ = __bool__ = __getattribute__ = _forbidden


class _Number(int, metaclass=_Meta):
    __eq__ = __ne__ = __lt__ = __hash__ = _forbidden


class _Label(str):
    __eq__ = __ne__ = __hash__ = _forbidden


def _direct_only(items):
    seen = []

    def visit(value):
        seen.append(value)
        return None

    result = candidate.run(visit, items)
    assert type(result) is tuple and result == (None,) * len(items)
    assert len(seen) == len(items)
    assert all(a is b for a, b in zip(seen, items))


def _check(items, function):
    seen = []

    def visit(key):
        seen.append(key)
        return function(key)

    result = candidate.run(visit, items)
    expected = tuple(map(function, items))
    assert type(result) is tuple and result == expected
    assert all(type(a) is type(b) for a, b in zip(result, expected))
    assert tuple(dict.fromkeys(seen)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    assert all(key in remaining for key in seen)


def _failure(items, bad, error):
    calls = []

    def visit(x):
        calls.append(x)
        if x == bad:
            raise error
        return False

    try:
        candidate.run(visit, items)
    except Exception as raised:
        if type(error) is StopIteration:
            assert type(raised) is RuntimeError
        else:
            assert raised is error
    else:
        raise AssertionError("callback failure was lost")
    assert calls[-1] == bad and calls.count(bad) == 1


def _mark(x):
    if x == -1:
        return None
    if x == -2:
        return False
    return x * 3


def main():
    assert candidate.run(_mark, (2, -1, 0, -2, 2)) == (6, None, 0, False, 6)
    _check((), abs)
    _check((-1,), _mark)
    for n in (63, 64, 65, 511, 512, 513, 1025):
        _check(tuple(range(n)), abs)
        _check((-1, -2, 0, 4, -1) * (n // 5) + (10,) * (n % 5), _mark)

    fresh = tuple(range(1000, 6120))
    busy = (-1, -2, 0, 8, 3) * 1061
    _check(fresh + busy, _mark)
    _check(busy + fresh, _mark)
    _check(busy, abs)
    _check(busy, _mark)
    _check(fresh + fresh[-512:] + fresh[-512:-480], _mark)
    _check(tuple(i // 2 for i in range(18000)), _mark)
    _check((1 << 160, -1, -2, -(1 << 160)) * 300, _mark)

    text = tuple("paper/" + "a" * 400 + str(i) for i in range(540))
    labels = tuple("Studio Ω " + str(i % 11) for i in range(1171))
    _check(text + labels + text, str.casefold)
    _check(labels[:350] + ("revised",) + labels[351:], len)
    _check(tuple(bytes((i % 13, 0, 255)) for i in range(1433)), bytes.hex)

    for outsider in (True, 1.0, {}, [], "x", b"x", _Hostile(), _Number(1)):
        _direct_only((1,) * 1024 + (outsider,))
        if type(outsider) is str or type(outsider) is bytes:
            _check((outsider,) * 135, len)
        else:
            _direct_only((outsider,) * 135)
    _direct_only(("copy",) * 129 + (_Label("copy"),))
    _direct_only((b"a",) * 512 + ("a",))
    _direct_only((1, True, 1.0, _Hostile(), {}) * 21)

    for error in (StopIteration("stop"), ValueError("stop")):
        _failure((4,), 4, error)
        _failure(tuple(range(111)), 17, error)
        _failure(busy, 8, error)
        _failure(fresh + busy, 1034, error)
        _failure(busy + fresh, 6029, error)
        _failure((1, 2, 3) * 60 + (False,), 2, error)


if __name__ == "__main__":
    main()
