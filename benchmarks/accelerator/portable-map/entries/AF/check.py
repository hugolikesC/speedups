"""Independent values, order and error checks for a bounded one-shot map."""

from sys import hash_info

from candidate import run


def convert(x):
    if type(x) is int:
        if x == -1:
            return False
        if x == -2:
            return None
        return x * 3 + 2
    if type(x) is bytes:
        return x[::-1]
    return x.swapcase()


def verify(xs):
    seen = []

    def traced(x):
        seen.append(x)
        return convert(x)

    expected = tuple(convert(x) for x in xs)
    result = run(traced, xs)
    assert type(result) is tuple and result == expected
    assert all(type(x) is type(y) for x, y in zip(result, expected))
    assert tuple(dict.fromkeys(seen)) == tuple(dict.fromkeys(xs))
    # The calls must also be a subsequence, including any recomputations.
    cursor = iter(xs)
    assert all(x in cursor for x in seen)


def forbidden(*args):
    raise AssertionError("unsafe use of a key or type")


class HostileMeta(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Hostile(metaclass=HostileMeta):
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = forbidden


class IntChild(int, metaclass=HostileMeta):
    __hash__ = __eq__ = __ne__ = __lt__ = forbidden


class StrChild(str):
    __hash__ = __eq__ = __ne__ = __lt__ = forbidden


def fallback(xs):
    seen = []

    def record(x):
        seen.append(x)
        return None

    result = run(record, xs)
    assert type(result) is tuple and result == (None,) * len(xs)
    assert len(seen) == len(xs) and all(a is b for a, b in zip(xs, seen))


def errors():
    # The second block begins with a previous hit, then needs a new key.
    warm = (2, 3) * 256 + (2, 3, 5, 4) * 128
    for xs in ((2, 5), (2,) * 40 + (5,), warm, (True,) * 40 + (5,)):
        for failure in (StopIteration, KeyError, ValueError, ArithmeticError):
            seen = []

            def bad(x):
                seen.append(x)
                if x == 5:
                    raise failure("failed conversion")
                return x

            try:
                run(bad, xs)
            except Exception as exc:
                expected = RuntimeError if failure is StopIteration else failure
                assert type(exc) is expected
                assert seen[-1] == 5 and seen.count(5) == 1 and 4 not in seen
            else:
                raise AssertionError("callback failure did not propagate")


def main():
    assert run(convert, (4, -2, -1, 4)) == (14, None, False, 14)
    verify(())
    verify((-1,))
    for n in (2, 31, 32, 33, 511, 512, 513, 1025):
        verify((-1, -2, 0, 6) * (n // 4) + tuple(range(n % 4)))
    ramp = tuple(range(9271))
    cycle = tuple((x - 18) << 211 for x in range(37)) * 291
    verify(ramp + cycle)
    verify(cycle + ramp)
    verify(cycle[:-1] + (7,))
    verify(tuple(hash_info.modulus * i for i in range(-15, 16)) * 45)
    verify(tuple(range(512)) + tuple(range(97, 609)) + tuple(range(111, 623)))
    verify(("oak", "", "leaf", "oak", "É") * 271 + ("new",))
    verify((b"aa", b"\x00", b"", b"cd") * 1001)
    # Nonperiodic blocks with a repeated first key force dictionary rollover.
    changing = tuple(511 * b + max(i - 1, 0) for b in range(14) for i in range(512))
    verify(changing + changing[:1536])
    verify((1,) * 210 + (3,) + (1,) * 237)
    for xs in ((True, False), (0.0, -0.0), (1, True, 1.0), (Hostile(),),
               (IntChild(3),), (StrChild("x"),), ({},), (b"x", "x")):
        fallback(xs * 60)
    fallback((1, 2) * 4600 + (IntChild(1),))
    fallback(("x",) * 1024 + (Hostile(),))
    letters = ("a", "b") * 600
    assert run(str.upper, letters) == ("A", "B") * 600
    assert run(str.lower, letters) == letters
    errors()


if __name__ == "__main__":
    main()
