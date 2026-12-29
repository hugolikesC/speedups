"""Deterministic tests for ordered two-stage evaluation."""

import candidate


def _same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for got, wanted in zip(actual, expected):
            _same(got, wanted)
    elif type(expected) is float:
        assert actual.hex() == expected.hex()
    else:
        assert actual == expected


def _check(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    _same(candidate.run(prepare, finish, items), expected)


def _identity(x):
    return x


def _forbidden(*args):
    raise AssertionError("unexpected operation on an ineligible value")


class _Meta(type):
    __eq__ = __ne__ = __hash__ = __bool__ = __repr__ = _forbidden


class _Opaque(metaclass=_Meta):
    __slots__ = ()
    __eq__ = __ne__ = __lt__ = __hash__ = _forbidden
    __len__ = __bool__ = __repr__ = __str__ = __iter__ = _forbidden


class _Unhashable:
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __repr__ = _forbidden


class _Number(int):
    __eq__ = __ne__ = __hash__ = __int__ = __bool__ = _forbidden


class _Text(str):
    __eq__ = __ne__ = __hash__ = __str__ = __bool__ = _forbidden


class _Bytes(bytes):
    __eq__ = __ne__ = __hash__ = __bytes__ = __bool__ = _forbidden


def _hand():
    # Extract the aisle from a bin code, then format its sign.
    bins = ("r-05", "r-17", "p-04", "r-05", "s-01", "p-19", "p-19", "r-06")
    expected = ("Aisle R", "Aisle R", "Aisle P", "Aisle R",
                "Aisle S", "Aisle P", "Aisle P", "Aisle R")
    answer = candidate.run(lambda code: code.partition("-")[0],
                           lambda aisle: "Aisle " + aisle.upper(), bins)
    _same(answer, expected)
    _same(candidate.run(_forbidden, _forbidden, ()), ())
    _same(candidate.run(abs, str, (-7,)), ("7",))
    _same(candidate.run(_identity, _identity, (None,)), (None,))


def _reuse():
    # All first-stage keys differ. Each of eleven intermediate groups recurs.
    items = tuple(range(12001))
    calls = []

    def finish(group):
        calls.append(group)
        return (None, False, 0, "", b"")[group % 5]

    expected = tuple((None, False, 0, "", b"")[(x % 11) % 5] for x in items)
    for _ in range(2):
        calls.clear()
        _same(candidate.run(lambda x: x % 11, finish, items), expected)
        assert calls == list(range(11))

    huge = 1 << 250
    _check(lambda x: huge + x, lambda x: (x, -x), items)
    _check(lambda x: x * x, str, items[:5000] + (3, -4, 6) * 3000)
    _check(lambda x: x // 2, lambda x: x + 900, (4, 8) * 5000 + items)
    _check(lambda x: x % 3081, lambda x: x + 1, items)
    _check(lambda x: x % 4096, lambda x: x + 1, items)
    assert hash(-1) == hash(-2)
    _check(_identity, lambda x: 3 * x, (-1, -2, -2, -1) * 1100)
    _check(lambda x: -1 - x % 2, _identity, items)


def _mixed():
    ineligible = (_Opaque(), _Unhashable(), _Number(4), _Text("r"), _Bytes(b"c"),
                  True, 1.0, None, False, (_Opaque(),)) * 80
    calls = []

    def observe(x):
        calls.append(type(x))
        return x

    answer = candidate.run(observe, observe, ineligible)
    assert type(answer) is tuple and len(answer) == len(ineligible)
    assert len(calls) == 2 * len(ineligible)
    for i, x in enumerate(ineligible):
        assert calls[2*i] is type(x) and calls[2*i+1] is type(x)
        assert type(answer[i]) is type(x)

    mixed = (1, True, 1.0, "1", b"1", "", b"", 0, -0.0, False, None)
    _check(_identity, _identity, mixed * 640)
    _check(lambda x: mixed[x % len(mixed)], _identity, tuple(range(5400)))
    _check(_identity, _identity, (0,) * 2048 + (b"",) * 2048 + ("",) * 2048 + (0,) * 64)

    # An unusual value outside the sample still needs a per-item type guard.
    for other in (_Number(0), _Opaque(), _Bytes(b"0"), "0", b"0", False):
        items = (0,) * 111 + (other,) + (0,) * 222
        result = candidate.run(_identity, _identity, items)
        assert type(result[111]) is type(other)
        assert type(result[110]) is type(result[112]) is int

    # A hostile final answer is never used as a cache sentinel or compared.
    opaque = _Opaque()
    result = candidate.run(lambda x: x % 3, lambda x: opaque, tuple(range(257)))
    assert len(result) == 257 and all(type(x) is _Opaque for x in result)


def _capacity():
    # Cross a block boundary with space for only part of another block.
    pool = tuple(i if i % 3 == 0 else str(i) if i % 3 == 1 else b"%d" % i
                 for i in range(4096))
    keys = pool[:3000] + pool[:1096] + pool[3000:] + pool * 2
    calls = []

    def finish(x):
        calls.append(x)
        return x

    result = candidate.run(keys.__getitem__, finish, tuple(range(len(keys))))
    _same(result, keys)
    _same(tuple(calls), pool)
    # The first new key in a full table starts fresh tables for all types.
    more = keys + (b"extra", "extra", -3, b"extra") + pool[::-1]
    _check(more.__getitem__, _identity, tuple(range(len(more))))

    def finish_or_raise(x):
        if type(x) is bytes and x == b"extra":
            raise KeyError("new group")
        return x

    seen = []

    def prepare(i):
        seen.append(i)
        return more[i]

    try:
        candidate.run(prepare, finish_or_raise, tuple(range(len(more))))
    except KeyError as exc:
        assert exc.args == ("new group",)
        assert seen == list(range(len(keys) + 1))
    else:
        raise AssertionError("lost callback error at table rollover")


def _failure(items, stage, error, before):
    events = []

    def prepare(value):
        events.append(("p", value))
        if stage == "p" and value == 12:
            raise error
        return value // 4

    def finish(group):
        events.append(("f", group))
        if stage == "f" and group == 3:
            raise error
        return group + 10

    try:
        candidate.run(prepare, finish, items)
    except Exception as caught:
        if type(error) is StopIteration:
            assert type(caught) is RuntimeError and caught.__cause__ is error
        else:
            assert caught is error
    else:
        raise AssertionError("lost callback error")
    assert events == before + [("p", 12)] + ([("f", 3)] if stage == "f" else [])


def _errors():
    first = [("p", 4), ("f", 1)]
    cached = first + [("p", 8), ("f", 2), ("p", 9)]
    for error_type in (StopIteration, KeyError, ValueError, TypeError):
        for stage in ("p", "f"):
            _failure((4, 12, 18), stage, error_type("short"), first)
            _failure((4, 4, 8, 9, 12, 14, 15, 18), stage, error_type("cached"), cached)


if __name__ == "__main__":
    _hand()
    _reuse()
    _mixed()
    _capacity()
    _errors()
