"""Functional checks for ordered two-stage reuse."""

import candidate


def _identity(x):
    return x


def _check(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    actual = candidate.run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(type(x) is type(y) and x == y for x, y in zip(actual, expected))


def _examples():
    orders = ("N4/blue", "H3/green", "V2/blue", "N4/blue")

    def shade(order):
        return order.split("/")[1]

    assert candidate.run(shade, str.upper, orders) == ("BLUE", "GREEN", "BLUE", "BLUE")
    assert candidate.run(shade, str.upper, ()) == ()
    assert candidate.run(shade, str.upper, orders[:1]) == ("BLUE",)
    _check(shade, str.upper, orders * 900)
    _check(shade, str.lower, orders * 900)
    _check(_identity, lambda x: None, (b"same",) * 5141)
    _check(_identity, lambda x: 2 * x, tuple(range(5103)))
    _check(lambda x: x % 3, (None, False, 0).__getitem__, tuple(range(2179)))
    text = ("north", "east", "west", "east") * 256
    binary = tuple(x.encode("ascii") for x in text)
    _check(_identity, _identity, text + binary + text + binary + text[:1])
    assert hash(-1) == hash(-2)
    _check(_identity, lambda x: 10 * x, (-1, -2, 0, 1, -2) * 789)
    _check(lambda x: -1 - (x % 2), lambda x: x + 8, tuple(range(1740)))
    # Distinct blocks with overlap exercise both partial gathers and table resets.
    pages = tuple(509 * j + i // 2 for j in range(9) for i in range(1024))
    _check(lambda x: x + 1, lambda x: x * x, pages)
    _check(lambda x: x // 2, lambda x: 3 * x, tuple(range(10321)))


def _late():
    requests = tuple(range(5000))
    prepared = []
    finished = []

    def prepare(x):
        prepared.append(x)
        return x if x < 3037 else "tray"

    def finish(x):
        finished.append(x)
        return False if type(x) is str else x + 1

    reply = candidate.run(prepare, finish, requests)
    assert tuple(prepared) == requests
    assert reply[:3037] == tuple(range(1, 3038))
    assert len(reply) == len(requests) and all(x is False for x in reply[3037:])
    assert 0 < finished.count("tray") < len(reply) - 3037

    # A new key in the last partial block begins during a direct stretch.
    finished.clear()
    partial = tuple(range(311))
    reply = candidate.run(lambda i: i if i < 201 else "tray", finish, partial)
    assert reply[:201] == tuple(range(1, 202))
    assert len(reply) == len(partial) and all(x is False for x in reply[201:])
    assert 0 < finished.count("tray") < len(partial) - 201

    burst = tuple(range(1973)) + (9100, 9101) * 700 + tuple(range(2000, 3451))
    prepared.clear()
    reply = candidate.run(prepare, _identity, burst)
    assert reply == tuple(x if x < 3037 else "tray" for x in burst)
    assert prepared.count(9100) < burst.count(9100)


def _deny(*args):
    raise AssertionError("unexpected object operation")


class _Strict(type):
    __eq__ = __ne__ = __hash__ = __bool__ = _deny


class _Opaque(metaclass=_Strict):
    __slots__ = ()
    __hash__ = None
    __repr__ = __str__ = __eq__ = __ne__ = __bool__ = __lt__ = _deny


class _Text(str, metaclass=_Strict):
    __hash__ = __eq__ = __ne__ = __bool__ = __repr__ = __str__ = _deny


class _Number(int, metaclass=_Strict):
    __hash__ = __eq__ = __ne__ = __bool__ = __repr__ = __int__ = _deny


class _Binary(bytes, metaclass=_Strict):
    __hash__ = __eq__ = __ne__ = __bool__ = __repr__ = __bytes__ = _deny


def _mixed():
    opaque = _Opaque()
    unsafe = (opaque, _Text("x"), _Number(1), _Binary(b"x"), True, False,
              1.0, -0.0, (opaque,), None)
    calls = []

    def observe(x):
        calls.append(x)
        return x

    unsupported = unsafe * 181
    reply = candidate.run(observe, observe, unsupported)
    assert type(reply) is tuple and len(reply) == len(unsupported)
    assert len(calls) == 2 * len(reply)
    for i, item in enumerate(unsupported):
        assert calls[2 * i] is item and calls[2 * i + 1] is item and reply[i] is item

    # Repeated exact keys surround an unsafe value outside the input sample.
    mixed = (b"x",) * 513 + ("x",) + (b"x",) * 510
    mixed += (1,) * 499 + unsafe + (1,) * (525 - len(unsafe))
    mixed += (b"x", "x", 1, True, 1.0, 0, False, opaque) * 175
    for items, prepare in ((mixed, _identity), (tuple(range(len(mixed))), mixed.__getitem__)):
        actual = candidate.run(prepare, _identity, items)
        assert type(actual) is tuple and len(actual) == len(mixed)
        for actual_value, expected in zip(actual, mixed):
            assert type(actual_value) is type(expected)
            if type(expected) is int or type(expected) is str or type(expected) is bytes:
                assert actual_value == expected
            else:
                assert actual_value is expected
    # Cached output objects also have no required equality or truth operations.
    returned = candidate.run(_identity, lambda x: opaque, ("pen", "pad") * 1121)
    assert len(returned) == 2242 and all(x is opaque for x in returned)


def _failure(items, trace, stage, error):
    events = []
    failure = error("callback failed")

    def prepare(x):
        events.append(("p", x))
        if stage == "p" and x == trace[-1]:
            raise failure
        return x

    def finish(x):
        events.append(("f", x))
        if stage == "f" and x == trace[-1]:
            raise failure
        return x + 1

    try:
        candidate.run(prepare, finish, items)
    except Exception as caught:
        if error is StopIteration:
            assert type(caught) is RuntimeError
        else:
            assert caught is failure
    else:
        raise AssertionError("lost callback failure")
    expected = [(s, x) for x in trace for s in ("p", "f")]
    if stage == "p":
        expected.pop()
    assert events == expected


def _errors():
    for stage in ("p", "f"):
        for error in (KeyError, StopIteration, ValueError):
            _failure((3, 4, 5), (3, 4), stage, error)
            _failure((6,) * 1030, (6,), stage, error)
            _failure((1, 2) * 512 + (2, 9, 1, 1) * 256, (1, 2, 9), stage, error)
            # Exercise calls on both sides of a direct segment and within it.
            for index in (0, 23, 24, 115, 215, 216, 502):
                _failure(tuple(range(503)), tuple(range(index + 1)), stage, error)


if __name__ == "__main__":
    _examples()
    _late()
    _mixed()
    _errors()
