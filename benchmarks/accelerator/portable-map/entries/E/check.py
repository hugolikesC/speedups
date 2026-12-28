"""Differential checks and call-order audits for the portable batch map."""

import candidate


def forbidden(*args, **kwargs):
    raise AssertionError("unsupported key operation")


class TrapMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Hostile(metaclass=TrapMeta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = __bool__ = forbidden


class SpecialInt(int, metaclass=TrapMeta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class SpecialText(str):
    __eq__ = __ne__ = __hash__ = forbidden


class SpecialBytes(bytes):
    __eq__ = __ne__ = __hash__ = forbidden


def convert(x):
    if x == 0:
        return None
    if x == 1:
        return False
    return x + 1


def audit(items, fn, exact=False):
    seen = []

    def observe(x):
        seen.append(x)
        return fn(x)

    expected = tuple(map(fn, items))
    got = candidate.run(observe, items)
    assert type(got) is tuple and len(got) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(got, expected))
    if exact:
        # Never compare or hash a hostile item, even in the test.
        assert len(seen) == len(items) and all(a is b for a, b in zip(seen, items))
    else:
        positions = iter(items)
        assert all(x in positions for x in seen)
        assert tuple(dict.fromkeys(seen)) == tuple(dict.fromkeys(items))
    return seen


def unsupported():
    def tag(x):
        if type(x) is bool:
            return False
        if type(x) is int:
            return 0
        if type(x) is float:
            return 0.0
        return None

    for items in ((True, False) * 40, (1, 1.0, True) * 32, (1.5,) * 32,
                  (1,) * 9000 + (True,), (b"one",) * 90 + ("one",),
                  ("one",) * 70 + (b"one",), (Hostile(),) * 75,
                  (SpecialInt(1),) * 100, (2,) * 35 + (SpecialInt(2),),
                  ("a",) * 2048 + (SpecialText("a"),),
                  (b"b",) * 79 + (SpecialBytes(b"b"),),
                  ("board",) * 100 + (Hostile(),), ({"a": 1}, [], None) * 80):
        audit(items, tag, True)


def traffic():
    cold = tuple(range(6000))
    hot = (0, 1, 4, -1, -2, 5, 3) * 800
    for items in (cold + hot, hot + cold, hot + cold + hot,
                  tuple(range(1024)) * 10 + tuple(range(41)),
                  tuple(1000 * b + max(i - 63, 0) for b in range(10) for i in range(1024))):
        audit(items, convert)
    # Hash collision, partial final repetitions, long and nearly periodic inputs.
    for width in (1, 3, 29, 107, 255, 512):
        tile = tuple(range(-2, width - 2))
        q, r = divmod(1024, width)
        block = tile * q + tile[:r]
        assert audit(block, convert) == list(tile)
        audit(block[:731] + (1 << 200,) + block[732:], convert)
    words = tuple("panel-" + str((i * i + 2 * i) % 19) for i in range(3097))
    audit(words, str.upper)
    audit(tuple(w.encode("ascii") for w in words), bytes.upper)
    # The first block seeds a cache. The middle block misses only in its interior.
    a, b = (1, 0, 2, 3) * 256, (1, 4, 2, 3) * 256
    assert audit(a + b + a, convert) == [1, 0, 2, 3, 4]
    audit(a + b + a, lambda x: x * 10)


def errors():
    for items, bad in (((1, 2, 3), 2), (tuple(range(256)), 111),
                       ((2, 3, 4, 5) * 100, 3), ((1,) * 65 + (True,), True),
                       ((1, 0, 2, 3) * 256 + (1, 4, 2, 3) * 256, 4)):
        for error in (StopIteration, KeyError, ValueError):
            calls = []

            def fail(x):
                calls.append(x)
                if type(x) is type(bad) and x == bad:
                    raise error("callback failed")
                return x

            try:
                candidate.run(fail, items)
            except Exception as exc:
                assert type(exc) is (RuntimeError if error is StopIteration else error)
                assert type(calls[-1]) is type(bad) and calls[-1] == bad
                assert sum(type(x) is type(bad) and x == bad for x in calls) == 1
            else:
                raise AssertionError("callback error was lost")


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    assert candidate.run(forbidden, ()) == ()
    assert candidate.run(convert, (0, 1, -1, 4, 1)) == (None, False, 0, 5, False)
    audit((9,), convert)
    unsupported()
    traffic()
    errors()
    print("All portable map checks passed")


if __name__ == "__main__":
    main()
