"""First-use behavior, strict type boundaries and exception order."""

from candidate import run


def identity(value):
    return value


def cells(width):
    return (width + 15) // 16


def display(count):
    return f"{16 * count} px"


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    actual = run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for want, got in zip(expected, actual):
        assert type(want) is type(got) and want == got


def batches():
    assert run(cells, display, ()) == ()
    assert run(cells, display, (17,)) == ("32 px",)
    widths = (15, 16, 17, 65, 0)
    assert run(cells, display, widths) == ("16 px", "16 px", "32 px", "80 px", "0 px")

    # Unique widths repeatedly land in the same size class.
    calls = []

    def format_once(count):
        calls.append(count)
        return display(count)

    full = tuple(range(1, 4097))
    assert run(cells, format_once, full) == tuple(display(cells(x)) for x in full)
    assert calls == list(range(1, 257))
    calls.clear()
    items = tuple(range(12307))
    assert run(cells, format_once, items) == tuple(display(cells(x)) for x in items)
    assert len(calls) < len(items)
    for size in (1, 31, 32, 33, 63, 127, 128, 255, 512, 4095, 4096, 4097, 8201):
        unique = items[:size]
        compare(identity, display, unique)
        compare(cells, display, unique)
        compare(cells, display, tuple(i % 9 for i in unique))

    repeat = (b"ab", b"abc", b"ab", b"xy", b"") * 2000
    compare(len, display, repeat)
    compare(identity, identity, ("x", "y", "x", "z") * 1100)
    compare(identity, identity, (-1, -2, -(1 << 241), 1 << 94) * 1100)
    compare(cells, display, (17,) * 128 + items[:4000] + (33,) * 4096)
    compare(cells, display, items[:4096] + (17,) * 4096 + items[:122])

    # Same integer hash, distinct values, and outputs with equal values of different types.
    assert hash(-1) == hash(-2)
    keys = (-1, -2, 0, 1, 2) * 1000
    replies = (False, 0, None, True, 1)
    compare(identity, lambda x: replies[x + 2], keys)
    compare(lambda x: -1 - (x % 2), lambda x: replies[x + 2], items)
    assert run(identity, lambda x: None, keys) == (None,) * len(keys)
    assert run(identity, lambda x: "new", keys) == ("new",) * len(keys)


def forbidden(*args):
    raise AssertionError("unexpected operation on an opaque value")


class Meta(type):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Opaque(metaclass=Meta):
    __slots__ = ()
    __getattribute__ = __str__ = __repr__ = forbidden
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = forbidden


class Unhashable:
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __bool__ = forbidden


class Number(int, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __int__ = forbidden


class Word(str, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __str__ = forbidden


class Data(bytes, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __bytes__ = forbidden


def opaque_values():
    unsafe = (Opaque(), Unhashable(), Number(1), Word("a"), Data(b"a"),
              True, False, 1.0, 0.0, None, (2, 3))
    seen = []

    def track(value):
        kind = type(value)
        if kind is not int and kind is not str and kind is not bytes:
            seen.append(kind)
        return value

    for prefix in ((), (1,), ("a",), (b"a",)):
        mixed = (prefix + unsafe + (1, 0, "a", b"a")) * 500
        # The direct stage returns each key as its own intermediate and output.
        seen.clear()
        result = run(track, track, mixed)
        assert type(result) is tuple and len(result) == len(mixed)
        assert all(type(x) is type(y) for x, y in zip(result, mixed))
        assert len(seen) == 2 * len(unsafe) * 500
        for i, kind in enumerate(seen):
            assert kind is type(unsafe[(i // 2) % len(unsafe)])

        # The same mixed types now appear only after preparation.
        seen.clear()
        result = run(mixed.__getitem__, track, tuple(range(len(mixed))))
        assert len(result) == len(mixed)
        assert all(type(x) is type(y) for x, y in zip(result, mixed))
        assert len(seen) == len(unsafe) * 500

    result = run(identity, lambda key: unsafe[0], (1, 2, 1) * 900)
    assert all(type(x) is Opaque for x in result)

    # An ineligible heading should not prevent reuse in the first interval.
    prepared = []

    def heading_or_code(item):
        if type(item) is int:
            prepared.append(item)
        return item

    records = (unsafe[0],) + (7, 8) * 120
    result = run(heading_or_code, identity, records)
    assert type(result[0]) is Opaque and result[1:] == records[1:]
    assert prepared == [7, 8]


def errors(n, bad, stage, error, fold=False):
    log = []

    def prepare(x):
        log.append(("prepare", x))
        if stage == "prepare" and x == bad:
            raise error("test failure")
        if fold and x < bad:
            return x % 3
        return x

    def finish(x):
        log.append(("finish", x))
        if stage == "finish" and x == bad:
            raise error("test failure")
        return x

    try:
        run(prepare, finish, tuple(range(n)))
    except Exception as exc:
        expected = RuntimeError if error is StopIteration else error
        assert type(exc) is expected
        if error is not StopIteration:
            assert exc.args == ("test failure",)
    else:
        raise AssertionError("callback exception lost")
    assert log[-1] == (stage, bad)
    assert [x for name, x in log if name == "prepare"] == list(range(bad + 1))
    if not fold:
        pairs = [(name, x) for x in range(bad) for name in ("prepare", "finish")]
        pairs.append(("prepare", bad))
        if stage == "finish":
            pairs.append(("finish", bad))
        assert log == pairs


def main():
    batches()
    opaque_values()
    for error in (StopIteration, KeyError, ValueError):
        for stage in ("prepare", "finish"):
            for n, bad in ((1, 0), (64, 0), (1024, 9), (1024, 701),
                           (4200, 4095), (4097, 4096), (8500, 4137)):
                errors(n, bad, stage, error)
            errors(9200, 231, stage, error, fold=True)

        # Source repeats suppress preparation until a new key fails.
        seen = []

        def reject_new(key):
            seen.append(key)
            if key == 3:
                raise error("new key")
            return key

        try:
            run(identity, reject_new, (9,) * 300 + (3, 4, 5))
        except Exception as exc:
            assert type(exc) is (RuntimeError if error is StopIteration else error)
            assert seen == [9, 3]
        else:
            raise AssertionError("missing error after a repeated prefix")


if __name__ == "__main__":
    main()
