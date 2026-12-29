"""Differential, callback-order and admission checks for the two-stage map."""

import sys

from candidate import _track_inputs, run


def same(value):
    return value


def audit(items, prepare, finish):
    counts = [0, 0]

    def p(x):
        counts[0] += 1
        return prepare(x)

    def f(y):
        counts[1] += 1
        return finish(y)

    actual = run(p, f, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for item, got in zip(items, actual):
        want = finish(prepare(item))
        kind = type(want)
        assert type(got) is kind
        if kind is int or kind is str or kind is bytes:
            assert got == want
        else:
            # These examples pass through the original unsupported objects.
            assert got is want
    return tuple(counts)


def reject(*args):
    raise AssertionError("unexpected operation")


class TrapMeta(type):
    __eq__ = __ne__ = __hash__ = __bool__ = reject


class Trap(metaclass=TrapMeta):
    __slots__ = ()
    __eq__ = __ne__ = __hash__ = __bool__ = __getattribute__ = reject
    __int__ = __str__ = __repr__ = __bytes__ = reject


class TrickyInt(Trap, int):
    pass


class TrickyText(Trap, str):
    pass


class TrickyBytes(Trap, bytes):
    pass


class Unhashable(Trap):
    __hash__ = None


def test_types():
    opaque = (Trap(), TrickyInt(0), TrickyText(""), TrickyBytes(b""),
              Unhashable(), None, False, True, 0.0, 1.0, ())
    modulus = sys.hash_info.modulus
    eligible = (0, "", b"", 1, "a", b"a", -1, -2, modulus, 2 * modulus)
    assert hash(-1) == hash(-2) and hash(0) == hash(modulus)
    mixed = (eligible + opaque) * 13
    count = len(eligible) + 13 * len(opaque)
    assert audit(mixed, same, same) == (count, count)
    assert audit(tuple(range(len(mixed))), mixed.__getitem__, same) == (len(mixed), count)
    assert audit(opaque * 11, same, same) == (11 * len(opaque),) * 2
    assert audit(opaque * 11, lambda x: b"", lambda y: opaque[0]) == (11 * len(opaque), 1)
    assert audit(eligible * 5, lambda x: opaque[0], same) == (len(eligible),) * 2
    assert audit(eligible * 5, same, lambda x: None) == (len(eligible),) * 2
    # Types not present in the sampling grid still need safe dispatch.
    plain = tuple(range(256))
    varied = plain[:37] + (opaque[1], opaque[4], b"") + plain[40:]
    assert not _track_inputs(varied)
    assert audit(varied, same, same) == (256, 256)


def test_periods():
    for n in range(16, 75):
        assert not _track_inputs(tuple(range(n)))
        for period in range(1, n):
            assert _track_inputs(tuple(i % period for i in range(n)))
    for k in (1, 2, 13, 31, 64, 67, 511, 1025, 2047, 4079, 4096):
        for n in (k + 1, 2 * k + 5):
            items = tuple(i % k for i in range(n))
            assert audit(items, same, str) == (k, k)
    unique = tuple(range(10000))
    assert audit(unique, same, str) == (10000, 10000)
    assert audit(unique, lambda x: str(x % 4013), len) == (10000, 4013)
    assert audit(unique, lambda x: x % 4096, same) == (10000, 4096)
    # Two adjacent occurrences per key, including after admission stops.
    assert audit(unique, lambda x: str(x // 2), len) == (10000, 5000)
    groups = tuple(i // 32 for i in range(8192))
    assert audit(groups, lambda x: x % 3, str) == (256, 3)
    # A raw hit between a new prepared key and its next occurrence.
    assert audit((3, 8, 3, 9), lambda x: x // 2, same) == (3, 2)


def test_capacity():
    # Occupancy is shared by the three lanes at each stage.
    keys = tuple(x for i in range(1500) for x in (i, str(i), str(i).encode()))
    n = len(keys)
    assert audit(keys * 2, same, same) == (2 * n - 4095,) * 2
    indices = tuple(range(2 * n))
    assert audit(indices, lambda i: keys[i % n], same) == (2 * n, 2 * n - 4095)
    # Pinned hits preserve the rotating slot. A new miss replaces it.
    stream = keys[:4095] + tuple(keys[j] for j in (4095, 8, 4095, 1, 4095, 4096, 4095))
    assert audit(stream, same, same) == (4098, 4098)
    assert audit(tuple(range(len(stream))), stream.__getitem__, same) == (len(stream), 4098)


def test_error(stage, error, items, at, prefix):
    trace = []

    def p(x):
        trace.append(("p", x))
        if stage == "p" and x == at:
            raise error
        return x // 2

    def f(x):
        trace.append(("f", x))
        if stage == "f" and x == at // 2:
            raise error
        return x

    try:
        run(p, f, items)
    except Exception as caught:
        if type(error) is StopIteration:
            assert type(caught) is RuntimeError and caught.__cause__ is error
        else:
            assert caught is error
    else:
        raise AssertionError("missing exception")
    expected = prefix + [("p", at)]
    if stage == "f":
        expected.append(("f", at // 2))
    assert trace == expected


def main():
    assert run(reject, reject, ()) == ()
    assert audit((False,), same, same) == (1, 1)
    tickets = (73, 71, 24, 31, 79, 32)
    assert run(lambda t: t // 10, lambda b: f"Bin {b:02d}", tickets) == (
        "Bin 07", "Bin 07", "Bin 02", "Bin 03", "Bin 07", "Bin 03")
    test_types()
    test_periods()
    test_capacity()
    prefix = [("p", 0), ("f", 0), ("p", 1), ("p", 2), ("f", 1), ("p", 3)]
    for stage in ("p", "f"):
        for error_type in (KeyError, StopIteration, ValueError, StopAsyncIteration):
            test_error(stage, error_type("stop"), (4,), 4, [])
            test_error(stage, error_type("stop"), (0, 1, 2, 0, 3, 4, 5), 4, prefix)
            test_error(stage, error_type("stop"), tuple(range(100)), 4, prefix)


if __name__ == "__main__":
    main()
