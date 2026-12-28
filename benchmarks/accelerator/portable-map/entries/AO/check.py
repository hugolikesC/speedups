"""Deterministic checks of results, callback ordering and type guards."""

from sys import hash_info

from candidate import run


def _check(items, function):
    calls = []

    def traced(x):
        calls.append(x)
        return function(x)

    expected = tuple(map(function, items))
    actual = run(traced, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    for value in calls:
        assert any(x == value for x in remaining)


def _forbidden(*args):
    raise AssertionError("unexpected key operation")


class _Meta(type):
    __eq__ = __ne__ = __hash__ = _forbidden


class _Hostile(metaclass=_Meta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = __bool__ = _forbidden


class _Number(int):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = _forbidden


def _unsupported():
    hostile = _Hostile()
    for items in (
        (hostile,) * 500,
        (_Number(2),) * 97,
        (2,) * 9216 + (hostile,),
        (b"word",) * 111 + ("word",),
        ("word",) * 133 + (b"word",),
        (1,) * 4097 + (True, 1.0, _Number(1)),
        (False, True, True) * 100,
        (1.0, -0.0, 0.0) * 30,
        ({"id": 3}, []) * 50,
    ):
        seen = []

        def tag(x):
            seen.append(x)
            return type(x) is bool

        actual = run(tag, items)
        assert len(seen) == len(items)
        assert all(a is b for a, b in zip(items, seen))
        assert type(actual) is tuple and len(actual) == len(items)
        assert all(a is (type(x) is bool) for a, x in zip(actual, items))


def _errors():
    warm = tuple(i // 3 for i in range(1024))
    for items in ((5, -8), (7, -8) * 200, tuple(range(60)) + (-8,),
                  warm + (3, 3, 3, -8, 8, 9) * 90):
        for error in (StopIteration, ValueError, KeyError, ArithmeticError):
            seen = []

            def fail(x):
                seen.append(x)
                if x == -8:
                    raise error("example")
                return x + 3

            try:
                run(fail, items)
            except Exception as exc:
                assert type(exc) is (RuntimeError if error is StopIteration else error)
                assert seen[-1] == -8 and seen.count(-8) == 1
            else:
                raise AssertionError("callback failure was lost")


def main():
    assert run(str, ()) == ()
    assert run(abs, (-4, 2, 0, -4)) == (4, 2, 0, 4)
    _check((1,), lambda x: None)
    burst = tuple(range(5120))
    cycle = (-3, 0, 11, 7, 2) * 1250
    for items in (burst + cycle, cycle + burst, burst + burst + cycle[:1]):
        _check(items, lambda x: (None, False, 0, True, x)[x % 5])
    _check((b"one",) * 9900, bytes.upper)
    _check(("hill", "lake", "path") * 3073 + ("end",), str.upper)
    _check(("a", "b") * 508 + ("a", "x", "a", "b") * 2, str.upper)

    # Overlapping batches of short runs fill the table and force compaction.
    groups = tuple(340 * j + i // 3 for j in range(12) for i in range(1024))
    _check(groups, lambda x: x - 41)
    _check(tuple(str(x).encode("ascii") for x in groups), lambda b: b + b"!")
    _check(tuple(map(str, groups)), lambda s: "(" + s + ")")
    _check(tuple((i // 3) * hash_info.modulus for i in range(513)), lambda x: -x)
    page = groups[:1024]
    _check(page * 9, lambda x: x + 1)
    _check(page * 9, lambda x: x - 1)
    _unsupported()
    _errors()


if __name__ == "__main__":
    main()
