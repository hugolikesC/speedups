"""Value, callback sequencing and error checks for the first-batch mapper."""

from candidate import run


def _forbidden(*args):
    raise AssertionError("the mapper inspected an opaque value")


class _Meta(type):
    __hash__ = __eq__ = __ne__ = _forbidden


class _Opaque(metaclass=_Meta):
    __slots__ = ()
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = _forbidden
    __bool__ = __str__ = __repr__ = __len__ = __iter__ = _forbidden


class _Number(int, metaclass=_Meta):
    __hash__ = __eq__ = __ne__ = __bool__ = __int__ = _forbidden


class _Text(str, metaclass=_Meta):
    __hash__ = __eq__ = __ne__ = __str__ = _forbidden


class _Blob(bytes, metaclass=_Meta):
    __hash__ = __eq__ = __ne__ = __bytes__ = _forbidden


class _Unhashable:
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = _forbidden


def _identity(x):
    return x


def _sheets(stickers):
    return (stickers + 11) // 12


def _packs(sheets):
    return divmod(sheets, 10)


def _equal(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            _equal(a, b)
    elif type(expected) is int or type(expected) is str or type(expected) is bytes:
        assert actual == expected
    else:
        assert actual is expected


def _compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    _equal(run(prepare, finish, items), expected)


def _values():
    example = (1, 12, 13, 121, 120, 24, 0, 12)
    manual = ((0, 1), (0, 1), (0, 2), (1, 1), (1, 0), (0, 2), (0, 0), (0, 1))
    _equal(run(_sheets, _packs, example), manual)
    _equal(run(_sheets, _packs, example * 1000), manual * 1000)
    _equal(run(_forbidden, _forbidden, ()), ())
    _equal(run(_sheets, _packs, (120,)), ((1, 0),))

    distinct = tuple(range(12001))
    _compare(lambda x: x + 9, lambda y: (y, y + 1), distinct)
    _compare(_sheets, _packs, distinct)
    _compare(_identity, _packs, tuple(i if i % 5 else 0 for i in distinct))
    _compare(_identity, lambda y: y.upper(), ("front", "back", "draw") * 3700)
    _compare(_identity, lambda y: y[::-1], (b"a", b"b", b"b") * 3500)
    _compare(lambda x: x % 7, _identity, distinct)
    _compare(lambda x: bytes((x % 11,)), _identity, distinct)
    _compare(lambda x: x if x < 3000 else x % 3, _packs, distinct)
    _compare(lambda x: x if x > 3000 else x % 3, _packs, distinct)

    # CPython gives -1 and -2 the same integer hash.
    colliding = (-1, -2, 0, 1 << 800, -(1 << 800)) * 90
    _compare(_identity, lambda x: x + 37, colliding)
    _compare(lambda x: colliding[x % 5], _identity, distinct)
    _equal(run(_identity, lambda _: None, colliding), (None,) * len(colliding))
    _equal(run(_identity, lambda _: False, colliding), (False,) * len(colliding))

    # Distinct inputs share a prepared value. No first-stage repeats supply it.
    finishes = []

    def render(key):
        finishes.append(key)
        return (key, None, False, 0)

    answers = run(lambda x: str(x % 4), render, distinct)
    _equal(answers, tuple((str(x % 4), None, False, 0) for x in distinct))
    assert finishes == ["0", "1", "2", "3"]


def _mixed():
    unusual = (_Opaque(), _Number(1), _Blob(b"x"), _Text("x"), _Unhashable(),
               False, True, 0.0, -0.0, None, (_Opaque(),))
    for first in (1, "x", b"x"):
        mixed = (first,) * 40 + ((1, "x", b"x", 0) + unusual) * 90
        _equal(run(_identity, _identity, mixed), mixed)
        _equal(run(lambda i: mixed[i], _identity, tuple(range(len(mixed)))), mixed)
        _equal(run(_identity, _identity, mixed[::-1]), mixed[::-1])

    # Ineligible arguments pass through individually at both stages.
    seen = []

    def observe(value):
        seen.append(value)
        return value

    raw = unusual * 100
    _equal(run(observe, observe, raw), raw)
    assert len(seen) == 2 * len(raw)
    assert all(x is raw[i // 2] for i, x in enumerate(seen))
    token = _Opaque()
    assert all(x is token for x in run(_identity, lambda _: token, (9,) * 1300))
    switches = (b"line",) * 1900 + ("line",) * 5000 + (1,) * 5000
    _equal(run(_identity, _identity, switches), switches)
    _equal(run(lambda i: switches[i], _identity, tuple(range(len(switches)))), switches)


def _order():
    events = []

    def prepare(x):
        events.append((x, "prepare"))
        return x + 1

    def finish(y):
        events.append((y - 1, "finish"))
        return y - 1

    for length in (1, 15, 16, 17, 255, 256, 257, 9001):
        events.clear()
        values = tuple(range(length))
        _equal(run(prepare, finish, values), values)
        assert events == [(x, stage) for x in values for stage in ("prepare", "finish")]


def _failures():
    # Exercise tiny direct mapping, prefix lookup, direct tails and both hot paths.
    for prefix in ((), (0, 1), tuple(range(100)), (0, 1) * 50,
                   (0, 3, 1, 4) * 25, tuple(range(1800))):
        for reduce in (False, True):
            for stage in ("prepare", "finish"):
                for error in (KeyError, ValueError, StopIteration):
                    events = []

                    def prepare(x):
                        events.append(("prepare", x))
                        if x < 0 and stage == "prepare":
                            raise error("application")
                        return x % 3 if reduce and x >= 0 else x

                    def finish(y):
                        events.append(("finish", y))
                        if y < 0 and stage == "finish":
                            raise error("application")
                        return y

                    try:
                        run(prepare, finish, prefix + (-1, -2))
                    except Exception as caught:
                        expected = RuntimeError if error is StopIteration else error
                        assert type(caught) is expected
                        if error is not StopIteration:
                            assert caught.args == ("application",)
                    else:
                        raise AssertionError("callback failure was suppressed")
                    assert events[-1] == (stage, -1)
                    assert ("prepare", -2) not in events
                    if stage == "finish":
                        assert events[-2] == ("prepare", -1)


def main():
    _values()
    _mixed()
    _order()
    _failures()
    print("PASS ordered composition, reuse, mixed and opaque values, failures")


if __name__ == "__main__":
    main()
