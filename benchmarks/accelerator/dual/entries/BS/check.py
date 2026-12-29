"""Differential checks for ordered, type-safe two-stage mapping."""

import candidate


def _forbidden(*args):
    raise AssertionError("examined an opaque value")


class _TrapMeta(type):
    __eq__ = __ne__ = __hash__ = __bool__ = _forbidden


class _Opaque(metaclass=_TrapMeta):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __repr__ = __str__ = __bool__ = __getattribute__ = _forbidden


class _Int(int, metaclass=_TrapMeta):
    __hash__ = __eq__ = __ne__ = __bool__ = __int__ = _forbidden


class _Text(str, metaclass=_TrapMeta):
    __hash__ = __eq__ = __ne__ = __bool__ = __str__ = _forbidden


class _Bytes(bytes, metaclass=_TrapMeta):
    __hash__ = __eq__ = __ne__ = __bool__ = __bytes__ = _forbidden


def _same(got, expected):
    assert type(got) is type(expected)
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for a, b in zip(got, expected):
            _same(a, b)
    else:
        assert got == expected


def _compare(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    _same(candidate.run(prepare, finish, items), expected)


def _playback():
    def seconds(track):
        return int(track.partition(" ")[0])

    def display(value):
        return f"{value // 60}:{value % 60:02d}"

    tracks = ("65 Chimes", "9 Bells", "65 Waves", "123 Echo", "65 Chimes")
    labels = ("1:05", "0:09", "1:05", "2:03", "1:05")
    for count in (0, 1, 5, 15, 16, 31, 32, 33, 129, 515):
        _same(candidate.run(seconds, display, (tracks * 103)[:count]),
              (labels * 103)[:count])


def _sharing():
    prepared, finished = [], []

    def prepare(x):
        prepared.append(x)
        return x % 7

    def finish(y):
        finished.append(y)
        return (None, False, 0, True, 1, "x", b"x")[y]

    distinct = tuple(range(8461))
    answers = tuple((None, False, 0, True, 1, "x", b"x")[i % 7] for i in distinct)
    for _ in range(2):
        prepared.clear()
        finished.clear()
        _same(candidate.run(prepare, finish, distinct), answers)
        assert tuple(prepared) == distinct
        assert tuple(dict.fromkeys(finished)) == tuple(range(7))
        assert len(finished) < len(distinct)
    prepared.clear()
    finished.clear()
    repeated = (3, 5, 6, 5, 1, 0, 2) * 733
    _same(candidate.run(prepare, finish, repeated), tuple(answers[x] for x in repeated))
    assert tuple(dict.fromkeys(prepared)) == tuple(dict.fromkeys(repeated))
    assert 0 < len(finished) <= len(prepared) < len(repeated)


def _mixed():
    opaque = (_Opaque(), _Int(1), _Text("one"), _Bytes(b"one"), (_Opaque(),),
              None, True, False, 0.0, 1.0, -0.0)
    events = []

    def passthrough(x):
        events.append("prepare")
        return x

    def finish(x):
        events.append("finish")
        return _Opaque()

    got = candidate.run(passthrough, finish, opaque * 27)
    assert type(got) is tuple and len(got) == len(opaque) * 27
    assert all(type(x) is _Opaque for x in got)
    assert events == ["prepare", "finish"] * len(got)

    def classify(x):
        kind = type(x)
        if kind is int or kind is bool or kind is str or kind is bytes:
            return x
        if kind is float:
            return "float"
        return "opaque"

    mixed = (0, False, b"one", "one", 1, True, -1, -2) + opaque
    _compare(lambda x: x, classify, mixed * 74)
    _compare(lambda i: mixed[i % len(mixed)], classify, tuple(range(970)))
    # Cached answers themselves need no equality, truth, hash or type checks.
    cached = candidate.run(lambda x: x, finish, (1, 2, 3) * 76)
    assert len(cached) == 228 and all(type(x) is _Opaque for x in cached)


def _collisions():
    # On CPython, -1 and -2 have the same hash. Text and bytes can collide too.
    big = 1 << 260
    keys = (-1, -2, -1, "a", b"a", "a", big, big + 4096, -big, 0)
    _compare(lambda x: x, lambda x: (x,), keys * 53)
    _compare(lambda i: keys[i % len(keys)], lambda x: (x,), tuple(range(1500)))
    fresh = tuple(range(9000))
    _compare(lambda x: x + big, lambda y: 2 * y, fresh)
    changing = fresh[:423] + keys * 53 + fresh[423:] + keys * 63
    _compare(lambda x: x, lambda x: (x,), changing)
    _compare(lambda x: x, lambda x: (x,), changing[::-1])


def _errors(n, position, in_finish, fault):
    trace = []

    def prepare(i):
        trace.append(("p", i))
        if i == position and not in_finish:
            raise fault
        return i

    def finish(i):
        trace.append(("f", i))
        if i == position and in_finish:
            raise fault
        return -i

    try:
        candidate.run(prepare, finish, tuple(range(n)))
    except Exception as error:
        if type(fault) is StopIteration:
            assert type(error) is RuntimeError
        else:
            assert error is fault
    else:
        raise AssertionError("callback error lost")
    expected = [(stage, i) for i in range(position) for stage in ("p", "f")]
    expected.append(("p", position))
    if in_finish:
        expected.append(("f", position))
    assert trace == expected


def _failure_after_hits():
    # A different key sharing an occupied slot must still reach the callback.
    fault = KeyError("second integer")

    def reject(x):
        if x == -2:
            raise fault
        assert x == -1
        return x

    for first, second in ((reject, lambda x: x), (lambda x: x, reject)):
        try:
            candidate.run(first, second, (-1,) * 87 + (-2, 0))
        except KeyError as error:
            assert error is fault
        else:
            raise AssertionError("collision hid an error")


def main():
    _playback()
    _sharing()
    _mixed()
    _collisions()
    _failure_after_hits()
    for n, pos in ((1, 0), (7, 5), (193, 8), (193, 54), (193, 192)):
        for stage in (False, True):
            for error in (KeyError("missing"), ArithmeticError("bad"), StopIteration()):
                _errors(n, pos, stage, error)
    print("PASS ordered mapping, sharing, exact types, opaque values, collisions and errors")


if __name__ == "__main__":
    main()
