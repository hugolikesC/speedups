"""Functional checks for independent batches. No external inputs."""

from candidate import run


def _check(items, transform):
    calls = []

    def observe(x):
        calls.append(x)
        return transform(x)

    expected = tuple(map(transform, items))
    actual = run(observe, items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))
    # Only homogeneous, plain keys reach this helper. Calls must form a
    # subsequence, and first calls must be in first-occurrence order.
    remaining = iter(items)
    assert all(x in remaining for x in calls)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))


def _forbidden(*args):
    raise AssertionError("unexpected comparison or hash")


class _Meta(type):
    __eq__ = __ne__ = __hash__ = _forbidden


class _Opaque(metaclass=_Meta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = _forbidden


class _Integer(int, metaclass=_Meta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = _forbidden


class _Text(str, metaclass=_Meta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = _forbidden


class _Data(bytes, metaclass=_Meta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = _forbidden


def _fallback(items):
    calls = []

    def record(x):
        calls.append(x)
        return None

    result = run(record, items)
    assert type(result) is tuple and result == (None,) * len(items)
    assert len(calls) == len(items)
    assert all(a is b for a, b in zip(calls, items))


def _errors(items):
    for exception in (KeyError, ValueError, StopIteration):
        calls = []
        error = exception("failed conversion")

        def convert(x):
            calls.append(x)
            if x == 7:
                raise error
            return x

        try:
            run(convert, items)
        except Exception as exc:
            if exception is StopIteration:
                assert type(exc) is RuntimeError
            else:
                assert exc is error
        else:
            raise AssertionError("lost callback error")
        assert calls[-1] == 7 and calls.count(7) == 1


def _category(x):
    if x < 0:
        return None
    if x == 0:
        return False
    return x % 3


def main():
    assert run(_category, ()) == ()
    assert run(_category, (4, -2, 0, 3, 4)) == (1, None, False, 0, 1)
    _check((0, -1, 3, -2, 7) * 73, _category)
    large = 1 << 183
    _check((-large, large, -1, -2, 0, large + 1) * 200, lambda x: x // 5)
    for n in (0, 1, 31, 32, 127, 128, 129):
        _check(tuple(range(n)), _category)

    cold = tuple(range(100, 2750))
    hot = (4, -1, 0, 3, 5, 6, 4) * 550
    traffic = cold + hot + cold[::-1] + hot[::-1]
    _check(traffic, _category)
    _check(traffic, lambda x: x - 11)
    _check(tuple(i // 3 for i in range(13000)), lambda x: str(x + 7))

    labels = tuple("tile-" + str(i) for i in range(1300))
    descriptions = tuple(("Shelf order " * 12) + str(i % 13) for i in range(1900))
    text = labels + descriptions + labels[::-1] + descriptions[::-1]
    _check(text, str.casefold)
    _check(tuple(s.encode() for s in reversed(text)), bytes.upper)

    for odd in (False, 1.0, {}, [], _Opaque(), _Integer(1), "one", b"one"):
        _fallback((1, 1, 2) * 3000 + (odd,))
    _fallback(("r",) * 500 + (_Text("r"),))
    _fallback((b"r",) * 500 + (_Data(b"r"),))
    _fallback((True, False) * 64)
    _fallback((0.0, -0.0, float("nan")) * 64)
    _fallback((_Opaque(),) * 64)
    _fallback((_Integer(2),) * 64)
    _fallback(({},) * 64)
    _fallback(("a", b"a") * 64)

    _errors((7,))
    _errors(tuple(range(200, 500)) + (7, 8))
    _errors((1, 2) * 64 + (1, 2, 7, 8) * 32)
    _errors((1, 2) * 64 + (7, 8) + (None,))
    print("Passed map, transition, fallback and error checks.")


if __name__ == "__main__":
    main()
