"""Deterministic differential and adversarial checks for the batch map."""

from candidate import run


def check(items, function, strict=False):
    calls = []

    def logged(item):
        calls.append(item)
        return function(item)

    expected = tuple(function(item) for item in items)
    actual = run(logged, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(x) is type(y) and x == y for x, y in zip(actual, expected))
    if strict:
        assert len(calls) == len(items)
        assert all(x is y for x, y in zip(calls, items))
    else:
        # Every call consumes a real position. The first occurrences keep order.
        positions = iter(items)
        for x in calls:
            assert any(x is y for y in positions)
        assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    return calls


def forbidden(*args):
    raise AssertionError("examined an ineligible value")


class OpaqueType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=OpaqueType):
    __eq__ = __ne__ = __hash__ = __lt__ = __bool__ = forbidden


class Number(int, metaclass=OpaqueType):
    __eq__ = __ne__ = __hash__ = __lt__ = __bool__ = forbidden


class Text(str, metaclass=OpaqueType):
    __eq__ = __ne__ = __hash__ = __lt__ = __bool__ = forbidden


def test_fallback():
    bad = Opaque()
    cases = (
        (bad,) * 10,
        (Number(1),) * 20,
        (Text("leaf"),) * 10,
        ([], {}, {"a": 1}, [0]) * 3,
        (False, True) * 10,
        (1.0, 2.0) * 10,
        (True, 1, 1.0, "1", b"1", False, 0) * 5,
        (7,) * 9001 + (Number(7),),
        ("leaf",) * 9001 + (bad,),
        (b"leaf",) * 9001 + ("leaf",),
    )
    for items in cases:
        check(items, lambda x: 0 if type(x) is int else False, strict=True)


def test_errors():
    for items, stop in (
        ((1,), 1),
        ((0, 1), 1),
        ((0, 1, 2), 1),
        ((1,) * 12, 1),
        ((0, 1, 0, 1, 2, 3), 1),
        (tuple(range(7)), 6),
        (tuple(range(9000)), 3000),
        ((0,) * 2048 + (1,) * 2048 + (2,), 1),
    ):
        for exception in (StopIteration, KeyError, ValueError):
            calls = []
            problem = exception("stop")

            def fail(x):
                calls.append(x)
                if x == stop:
                    raise problem
                return None

            try:
                run(fail, items)
            except Exception as caught:
                if exception is StopIteration:
                    assert type(caught) is RuntimeError
                else:
                    assert caught is problem
            else:
                raise AssertionError("lost a callback error")
            assert calls[-1] == stop and calls.count(stop) == 1


def test_fresh_calls():
    calls = []

    def count_word(word):
        calls.append(word)
        return len(word)

    words = ("clay", "oak", "clay") * 5000
    for _ in range(2):
        calls.clear()
        assert run(count_word, words) == (4, 3, 4) * 5000
        assert calls == ["clay", "oak"]


def main():
    assert run(bytes.strip, (b" bed ", b" pot")) == (b"bed", b"pot")
    check((), forbidden)
    check(("one",), str.upper)
    check((17, 0, 2), lambda n: n * n)
    check((b"root",) * 9001, lambda word: None)
    check((b"fern ", b"reed", b"reed", b"ash  ") * 2601, bytes.rstrip)
    check((-1, -2, -1, 0, 1, -2) * 1500, lambda x: (None, False, 0, 1)[x + 2])
    for n in (5, 6, 511, 512, 513, 2048, 4095, 4096, 4097, 8193):
        check(tuple(range(n)), abs)
        check(tuple(i % 19 for i in range(n)), lambda x: x % 2 == 0)

    fresh = tuple("tray " + str(i) for i in range(6144))
    repeated = tuple("  terracotta " * 10 + str(i % 7) for i in range(6144))
    for items in (fresh + repeated, repeated + fresh):
        calls = check(items, str.strip)
        assert len(calls) < len(items)

    # Overlap between two dissimilar windows, then a shift to an entirely new set.
    wide = tuple(range(2047)) + (0,)
    changed = tuple(range(1024, 3072))
    calls = check(wide + changed + tuple(range(5000, 7048)), abs)
    assert calls == list(range(3072)) + list(range(5000, 7048))
    # Repeats that the sparse probe can miss must still give exact answers.
    sparse = tuple(range(100)) + (99,) * 20 + tuple(range(120, 4096))
    check(sparse, lambda x: x + 1)
    test_fallback()
    test_errors()
    test_fresh_calls()
    print("Batch map checks passed.")


if __name__ == "__main__":
    main()
