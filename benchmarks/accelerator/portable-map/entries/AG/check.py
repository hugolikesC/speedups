"""Independent result, ordering, fallback and failure checks."""

import candidate


def _forbidden(*args):
    raise AssertionError("input or type inspected through a comparison or hash")


class _Meta(type):
    __eq__ = __ne__ = __hash__ = _forbidden


class _Hostile(metaclass=_Meta):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = __le__ = __ge__ = _forbidden


class _Number(int, metaclass=_Meta):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = __le__ = __ge__ = _forbidden


def _tag(x):
    if type(x) is int:
        return (None, False, 0, x * 3, str(x % 19))[x % 5]
    if type(x) is bytes:
        return x.upper()
    if type(x) is str:
        return x.casefold()
    if type(x) is bool:
        return x
    return "other"


def _compare(inputs, fallback=False):
    expected = tuple(map(_tag, inputs))
    calls = []

    def recorded(x):
        calls.append(x)
        return _tag(x)

    actual = candidate.run(recorded, inputs)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))
    if fallback:
        assert len(calls) == len(inputs)
        assert all(x is y for x, y in zip(calls, inputs))
    else:
        assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(inputs))
        remaining = iter(inputs)
        assert all(value in remaining for value in calls)


def _errors():
    for sequence in ((0, 1, 2), (0, 1, 2) * 100, (2,) * 90, tuple(range(70)),
                     (0, 1) * 1100 + (2, 3) * 1200, (0,) * 100 + (2, _Hostile())):
        for exception in (StopIteration, KeyError, ValueError, ArithmeticError):
            seen = []

            def fail(x):
                seen.append(x)
                if type(x) is int and x == 2:
                    raise exception("stop here")
                return None

            try:
                candidate.run(fail, sequence)
            except Exception as error:
                target = RuntimeError if exception is StopIteration else exception
                assert type(error) is target
                assert seen[-1] == 2
                assert 2 not in seen[:-1]
            else:
                raise AssertionError("the error was lost")


def main():
    assert candidate.run(lambda x: x + 10, (2, -1, 2)) == (12, 9, 12)
    assert candidate.run(_tag, ()) == ()
    assert candidate.run(_tag, (5, 6, 7, 8, 9) * 17) == (None, False, 0, 24, "9") * 17
    for size in (1, 2, 31, 32, 63, 64, 2047, 2048, 2049, 4097):
        _compare((0,) * size)
        _compare(tuple(range(size)))

    cycle = tuple(range(-7, 24)) * 207
    changing = tuple(range(10000, 16000))
    _compare(changing + cycle)
    _compare(cycle + changing)
    _compare((0, 2, 0, 3, 1, 2) * 711 + (0, 8))
    _compare(tuple(0 if i % 64 == 0 else i for i in range(12289)))
    _compare((-1, -2, 1 << 1024, 1, -(1 << 1024), -2) * 200)
    _compare(("WING", "ß", "Café", "", "WING", "OPEN") * 1500)
    _compare(tuple(bytes((i % 23,)) for i in range(9701)))

    for other in (_Hostile(), _Number(1), False, True, 1.0, {}, [], "1", b"1"):
        _compare((0, 1) * 5000 + (other,), True)
        if type(other) is not str and type(other) is not bytes:
            _compare((other,) * 100, True)
    _compare((True, 1, False, 0, 0.0, "row", b"row") * 40, True)
    _compare((b"row",) * 3000 + ("row",), True)
    _errors()

    again = (1, 2) * 120
    assert all(x is None for x in candidate.run(lambda _: None, again))
    assert all(x is False for x in candidate.run(lambda _: False, again))
    print("PASS order, exact types, traffic changes, mixed inputs and exceptions")


if __name__ == "__main__":
    main()
