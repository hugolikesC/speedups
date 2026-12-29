"""Correctness checks for the adaptive two-stage map."""

import candidate


def _exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            _exact(a, b)
    else:
        assert actual == expected


def _check(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    _exact(candidate.run(prepare, finish, items), expected)


def _trays():
    # Print jobs use trays of 32 sheets. The colour identifies a job.
    def trays(job):
        return (int(job.partition("-")[0]) + 31) // 32

    def label(count):
        return "1 tray" if count == 1 else f"{count} trays"

    tickets = ("32-blue", "33-ochre", "64-cream", "32-blue", "65-green")
    expected = ("1 tray", "2 trays", "2 trays", "1 tray", "3 trays")
    _exact(candidate.run(trays, label, ()), ())
    _exact(candidate.run(trays, label, tickets[:1]), ("1 tray",))
    _exact(candidate.run(trays, label, tickets), expected)
    _exact(candidate.run(trays, label, tickets * 100), expected * 100)


def _traffic():
    # Distinct sources can bypass repeated final conversions.
    data = tuple(range(9001))
    calls = []

    def prepare(x):
        calls.append(("p", x))
        return x % 4

    def finish(x):
        calls.append(("f", x))
        return (None, False, 0, b"")[x]

    _exact(candidate.run(prepare, finish, data), (None, False, 0, b"") * 2250 + (None,))
    assert [x for step, x in calls if step == "p"] == list(data)
    assert [x for step, x in calls if step == "f"] == [0, 1, 2, 3]

    # Repeated sources and repeated intermediates in the same window.
    calls.clear()
    items = tuple(range(8)) * 99
    _check(lambda x: x % 4, lambda x: (None, False, 0, b"")[x], items)
    _exact(candidate.run(prepare, finish, items), (None, False, 0, b"") * 198)
    assert [x for step, x in calls if step == "p"] == list(range(8))
    assert [x for step, x in calls if step == "f"] == [0, 1, 2, 3]

    # All distinct at both stages. This also checks delivery order in map spans.
    events = []

    def forward(x):
        events.append(("p", x))
        return x + 1

    def backward(y):
        events.append(("f", y))
        return y - 1

    _exact(candidate.run(forward, backward, data), data)
    assert events == [event for x in data for event in (("p", x), ("f", x + 1))]

    wide = 2**203 + 17
    repeated = (-1, -2, wide, 0, -wide) * 911
    assert hash(-1) == hash(-2)
    _check(lambda x: x, lambda y: y * 11, repeated)
    _check(lambda x: -1 - x % 2, lambda y: (y, str(y)), data)
    for job in (data + repeated, repeated + data, data + repeated + data):
        _check(lambda x: x % 71, lambda y: (y, y % 3), job)
    _check(str.upper, str.lower, ("ax", "Ax", "BY", "by") * 89)
    _check(bytes.lower, bytes.upper, (b"AX", b"ax", b"by", b"BY") * 89)
    # Both tables need resets when new pairs keep arriving.
    _check(lambda x: str(x), len, tuple(i // 2 for i in data))
    _check(lambda x: (x // 2).to_bytes(2, "big"), bytes.hex, data)
    _check(lambda x: x % 2, lambda y: y + 1, data)
    _check(lambda x: x % 2, lambda y: y - 1, data)


def _changing():
    # The middle stage becomes repetitive after a long distinct prefix,
    # then stops sharing again. Source keys remain distinct throughout.
    seen = []

    def prepare(x):
        return -1 if 2200 <= x < 5100 else x

    def finish(y):
        seen.append(y)
        return y + 7

    items = tuple(range(6400))
    expected = tuple(prepare(x) + 7 for x in items)
    _exact(candidate.run(prepare, finish, items), expected)
    assert 0 < seen.count(-1) < 2900
    assert [x for x in seen if x >= 0] == list(range(2200)) + list(range(5100, 6400))

    # One repeated intermediate near the start, around several cutoffs.
    for n in (0, 1, 23, 24, 25, 95, 96, 97, 191, 192, 193, 769):
        _check(lambda x: x // 2 if x < 2 else x, str, items[:n])


def _forbidden(*args, **kwargs):
    raise AssertionError("an ineligible object was inspected")


class _Meta(type):
    __eq__ = __ne__ = __hash__ = _forbidden


class _Opaque(metaclass=_Meta):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __lt__ = __bool__ = __repr__ = _forbidden


class _Number(int, metaclass=_Meta):
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = __int__ = _forbidden


class _Text(str, metaclass=_Meta):
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = __str__ = _forbidden


class _Packet(bytes, metaclass=_Meta):
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = __bytes__ = _forbidden


def _mixed():
    odd = (_Number(1), _Text("x"), _Packet(b"x"), _Opaque(), (_Opaque(),), True, 1.0, None)
    events = []

    def echo(x):
        events.append("p")
        return x

    def opaque(x):
        events.append("f")
        return _Opaque()

    result = candidate.run(echo, opaque, odd * 100)
    assert type(result) is tuple and all(type(x) is _Opaque for x in result)
    assert events == ["p", "f"] * (len(odd) * 100)

    def tag(x):
        if type(x) is int:
            return 0
        if type(x) is bool:
            return False
        if type(x) is str:
            return "x"
        if type(x) is bytes:
            return b"x"
        if type(x) is float:
            return x.hex()
        return None

    mixed = (1, 0, "x", b"x", True, False, 0.0, -0.0) + odd
    for keys in (mixed, mixed[2:] + mixed[:2], mixed[3:] + mixed[:3]):
        _check(lambda x: x, tag, keys * 100)
        _check(lambda i: keys[i % len(keys)], tag, tuple(range(2049)))
    _check(lambda x: x, tag, ("x",) * 511 + (b"x",) * 1300 + (1,) * 1024 + odd)
    # Reusing arbitrary results must require no comparison or truth test.
    result = candidate.run(lambda x: x, lambda y: _Opaque(), (1, 2) * 500)
    assert type(result) is tuple and all(type(x) is _Opaque for x in result)


def _errors():
    # Tiny, observation, cold map, hot source, hot middle and combined paths.
    cases = (((), False), (tuple(range(12)), False), (tuple(range(90)), False),
             ((1, 2) * 20, False), (tuple(range(40)), True),
             (tuple(range(8)) * 6, True), (tuple(range(2000)), False))
    for prefix, collapse in cases:
        items = prefix + (-1, -2)
        for step in ("p", "f"):
            for error in (KeyError("absent"), StopIteration("stopped"), ValueError("bad")):
                trace = []

                def prepare(x):
                    trace.append(("p", x))
                    if x == -1 and step == "p":
                        raise error
                    return x % 3 if collapse and x >= 0 else x

                def finish(y):
                    trace.append(("f", y))
                    if y == -1 and step == "f":
                        raise error
                    return y

                try:
                    candidate.run(prepare, finish, items)
                except RuntimeError:
                    assert type(error) is StopIteration
                except (KeyError, ValueError) as caught:
                    assert caught is error
                else:
                    raise AssertionError("callback failure was suppressed")
                assert trace[-1] == (step, -1) and ("p", -2) not in trace
                if step == "f":
                    assert trace[-2] == ("p", -1)


if __name__ == "__main__":
    _trays()
    _traffic()
    _changing()
    _mixed()
    _errors()
