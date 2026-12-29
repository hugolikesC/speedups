"""Deterministic comparisons with fresh, ordered evaluation."""

import sys

import candidate


def identity(x):
    return x


def _forbidden(*args):
    raise AssertionError("an opaque value was inspected")


class DifficultType(type):
    __hash__ = __eq__ = __ne__ = __bool__ = _forbidden


class Opaque(metaclass=DifficultType):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __bool__ = __lt__ = __str__ = __repr__ = _forbidden
    __iter__ = __len__ = __int__ = __bytes__ = _forbidden


class Number(int):
    __eq__ = __ne__ = __hash__ = __bool__ = _forbidden


class Word(str):
    __eq__ = __ne__ = __hash__ = __bool__ = __len__ = _forbidden


class Data(bytes):
    __eq__ = __ne__ = __hash__ = __bool__ = __len__ = _forbidden


def _same(a, b):
    assert type(a) is type(b)
    if type(a) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            _same(x, y)
    elif type(a) is not Opaque:
        assert a == b


def _check(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    actual = candidate.run(prepare, finish, items)
    _same(actual, expected)


def _rack(parcel):
    return parcel // 50


def _print_range(rack):
    return f"{50 * rack:04d} to {50 * rack + 49:04d}"


def _cases():
    parcels = (137, 149, 150, 137, 0)
    _same(candidate.run(_rack, _print_range, parcels),
          ("0100 to 0149", "0100 to 0149", "0150 to 0199", "0100 to 0149", "0000 to 0049"))
    _check(_rack, _print_range, ())
    _check(_rack, _print_range, (50,))
    for n in (15, 16, 31, 32, 33, 255, 256, 257, 513, 10433):
        rows = tuple(range(n))
        _check(identity, str, rows)
        _check(_rack, _print_range, rows)
        _check(lambda x: x % 11, lambda x: -x, rows)
        _check(str.lower, len, ("SHELF",) * n)

    raw = tuple(range(2501)) + (8, 9, 10, 8) * 715 + tuple(range(2600))
    _check(_rack, _print_range, raw)
    _check(identity, lambda x: None, raw)
    _check(identity, lambda x: False, raw)
    _check(identity, lambda x: Opaque(), raw)
    _check(identity, lambda x: 0, raw)
    _check(identity, identity, (None,) * 1025)
    _check(bytes.lower, bytes.upper, (b"B", b"C", b"B", b"A") * 600)
    _check(str.lower, str.upper, ("A", "A", "B", "C") * 500)
    _check(identity, identity, ("abc",) * 256 + (b"abc",) * 256 + ("abc",) * 256)
    period = tuple(range(256))
    _check(identity, str, tuple(range(-512, 0)) + period * 6 + period[:61])
    # Partly overlapping groups fill the raw table and force its reset.
    groups = tuple(x for base in (0, 64, 128, 192, 64, 256, 512, 0)
                   for x in tuple(range(base, base + 128)) * 2)
    _check(lambda x: x // 3, _print_range, groups)
    modulus = sys.hash_info.modulus
    colliding = (0, -1, -2, modulus, -modulus, 3 * modulus, 2**170)
    _check(identity, lambda x: (x, -x), colliding * 200)
    _check(lambda x: colliding[x % len(colliding)], str, tuple(range(3000)))


def _late_change():
    prepared = []
    finished = []

    def read(x):
        prepared.append(x)
        return x if x < 1800 or x >= 6400 else -(x % 9) - 1

    def render(key):
        finished.append(key)
        return 2 * key

    inputs = tuple(range(8811))
    expected = tuple(2 * (x if x < 1800 or x >= 6400 else -(x % 9) - 1) for x in inputs)
    _same(candidate.run(read, render, inputs), expected)
    assert tuple(prepared) == inputs
    assert len(finished) < len(inputs)

    # Keep inserting new keys of each supported type through table resets.
    def sections(x):
        key = x // 9
        if x % 3 == 0:
            return key
        if x % 3 == 1:
            return str(key)
        return str(key).encode("ascii")

    _check(sections, identity, tuple(range(12051)))


def _mixed():
    special = (0, False, 0.0, Number(0), 1, True, 1.0, "A", b"A",
               Word("A"), Data(b"A"), Opaque(), None, (Opaque(),))

    def describe(x):
        t = type(x)
        if t is int:
            return x
        if t is bool or t is float or t is str or t is bytes:
            return x
        if t is Opaque:
            return "opaque"
        if t is Word:
            return "word"
        if t is Data:
            return "data"
        return None

    _check(identity, describe, special * 175)
    _check(lambda x: special[x % len(special)], describe, tuple(range(3000)))
    for value in (Opaque(), Number(0), Data(b"X"), Word("X"), False, 0.0):
        _check(identity, describe, (value,) * 300)
        _check(identity, describe, (0,) * 213 + (value,) + (0,) * 60)
    _check(identity, describe, ("X",) * 203 + (b"X",) + ("X",) * 120)
    # The block starts agree, but neither block permits a tuple comparison.
    almost = tuple((0,) * 99 + (Opaque(),) + (0,) * 156 for _ in range(2))
    _check(identity, describe, almost[0] + almost[1])

    finishes = []

    def observe(value):
        finishes.append(type(value))
        return None

    opaque = (Opaque(), Number(1), Word("X"), Data(b"X"), 1.0, True) * 100
    _same(candidate.run(identity, observe, opaque), (None,) * len(opaque))
    assert len(finishes) == len(opaque)
    assert all(t is type(x) for t, x in zip(finishes, opaque))


def _error(rows, order, target, stage, error):
    events = []

    def first(x):
        events.append(("prepare", x))
        if stage == "prepare" and x == target:
            raise error
        return x

    def second(x):
        events.append(("finish", x))
        if stage == "finish" and x == target:
            raise error
        return x

    try:
        candidate.run(first, second, rows)
    except Exception as exc:
        if isinstance(error, StopIteration):
            assert type(exc) is RuntimeError
        else:
            assert exc is error
    else:
        raise AssertionError("expected a callback error")

    expected = []
    for x in order:
        expected.append(("prepare", x))
        if x == target and stage == "prepare":
            break
        expected.append(("finish", x))
        if x == target:
            break
    assert events == expected


def main():
    _cases()
    _late_change()
    _mixed()
    for error in (KeyError, StopIteration, ValueError):
        for stage in ("prepare", "finish"):
            for size, index in ((1, 0), (18, 7), (400, 31), (400, 32), (400, 399)):
                rows = tuple(range(size))
                _error(rows, rows, index, stage, error("failure"))
            _error((3, 3, 1, 4, 7) * 80, (3, 1, 4, 7), 4, stage, error("failure"))
    print("PASS")


if __name__ == "__main__":
    main()
