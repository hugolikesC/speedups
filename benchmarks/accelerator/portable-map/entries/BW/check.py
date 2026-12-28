"""Deterministic value, call-order and error checks for a single batch."""

import sys

import candidate


def check(items, convert, reusable=True):
    calls = []

    def record(x):
        calls.append(x)
        return convert(x)

    actual = candidate.run(record, items)
    expected = tuple(convert(x) for x in items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want
    if reusable:
        # Calls form a subsequence, and first occurrences keep their order.
        positions = iter(items)
        assert all(key in positions for key in calls)
        assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    else:
        assert len(calls) == len(items)
        assert all(a is b for a, b in zip(calls, items))


def forbidden(*args):
    raise AssertionError("comparison or hashing on the direct path")


class UnfriendlyType(type):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class Unfriendly(metaclass=UnfriendlyType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class SpecialInt(int, metaclass=UnfriendlyType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def tag(x):
    if type(x) is bool:
        return False
    if type(x) is int:
        return 0
    if type(x) is float:
        return "number"
    if type(x) is str:
        return "text"
    if type(x) is bytes:
        return b"bytes"
    return None


def mixed():
    hostile = Unfriendly()
    subclass = SpecialInt(1)
    for other in (True, 1.0, "1", b"1", {}, hostile, subclass):
        check((1,) * 2050 + (other,), tag, False)
        check((other,) * 100 + (1,), tag, False)
    check((hostile,) * 256, tag, False)
    check((subclass,) * 256, tag, False)
    check((True, False) * 128, tag, False)
    check((1.0, -0.0, 0.0) * 128, tag, False)
    check((b"odd",) * 80 + ("odd",), tag, False)
    check(("odd",) * 80 + (b"odd",), tag, False)


def errors():
    for items in ((1, -1, 3), tuple(range(100)) + (-1, 2),
                  (3, 7) * 512 + (7, -1, 9) * 50):
        for error in (StopIteration, KeyError, ValueError):
            seen = []

            def fail(x):
                seen.append(x)
                if x == -1:
                    raise error("stopped")
                return x

            try:
                candidate.run(fail, items)
            except Exception as exc:
                wanted = RuntimeError if error is StopIteration else error
                assert type(exc) is wanted and seen[-1] == -1
                assert seen.count(-1) == 1
            else:
                raise AssertionError("callback failure was hidden")


def main():
    assert candidate.run(abs, ()) == ()
    assert candidate.run(lambda x: 2 * x - 1, (4, 1, 4, -2)) == (7, 1, 7, -5)
    check((1,), tag)
    unique = tuple(range(5127))
    cycle = tuple(i % 37 for i in range(4411))
    bursts = (7,) * 301 + (-4,) * 2103 + (9,) * 87 + (7,) * 1527
    outputs = (None, False, 0, -2**130, b"", "yes", ())
    for batch in (unique + cycle, cycle + unique, bursts + unique, unique + bursts):
        check(batch, lambda x: outputs[x % len(outputs)])
    row = tuple(range(1024))
    check(row * 3 + row[:37], lambda x: x + 3)
    check(cycle[:1023] + (12345,), lambda x: x * 2)
    check(tuple(2000 * (i // 1024) + max(0, i % 1024 - 5)
                for i in range(9231)), abs)
    check(tuple(5 + sys.hash_info.modulus * (i % 11) for i in range(256)),
          lambda x: -x)
    words = tuple("tray-" + str(x % 17) for x in range(2209))
    check(words, str.upper)
    check(tuple(w.encode("ascii") for w in words), bytes.upper)
    check(words, lambda x: None)
    check(words, lambda x: False)
    mixed()
    errors()


if __name__ == "__main__":
    main()
