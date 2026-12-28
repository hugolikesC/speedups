"""Differential checks for block reuse and the ordered fallback."""

from sys import hash_info

import candidate


def verify(items, transform):
    expected = tuple(map(transform, items))
    calls = []

    def tracked(item):
        calls.append(item)
        return transform(item)

    actual = candidate.run(tracked, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(x) is type(y) and x == y for x, y in zip(actual, expected))
    # These inputs all have the same safe exact type.
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    assert all(item in remaining for item in calls)
    return calls


def forbidden(*args):
    raise AssertionError("the fallback compared or hashed an input")


class UnfriendlyMeta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Object(metaclass=UnfriendlyMeta):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


class Label(str):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


class Number(int):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


class Tag(bytes):
    __eq__ = __ne__ = __lt__ = __hash__ = forbidden


def fallback(items):
    calls = []

    def track(item):
        calls.append(item)
        if type(item) is bool:
            return False
        if type(item) is int:
            return 0
        return None

    got = candidate.run(track, items)
    assert type(got) is tuple and len(got) == len(items) == len(calls)
    for original, seen, value in zip(items, calls, got):
        assert original is seen
        if type(original) is bool:
            assert value is False
        elif type(original) is int:
            assert type(value) is int and value == 0
        else:
            assert value is None


def expect_error(items, key, exception):
    calls = []

    def fail(item):
        calls.append(item)
        if item == key:
            raise exception("bad row")
        return item

    try:
        candidate.run(fail, items)
    except Exception as exc:
        expected = RuntimeError if exception is StopIteration else exception
        assert type(exc) is expected
        assert calls[-1] == key and calls.count(key) == 1
    else:
        raise AssertionError("missing computation error")


def main():
    assert candidate.run(str.upper, ()) == ()
    assert candidate.run(str.upper, ("lobby", "A1", "lobby")) == ("LOBBY", "A1", "LOBBY")
    assert candidate.run(lambda x: None, (0,)) == (None,)

    changing = tuple("gallery %d / " % i + "main hall " * (i % 20) for i in range(4608))
    repeated = tuple("aisle %02d" % (i % 13) for i in range(5120))
    verify(changing + repeated, str.upper)
    verify(repeated + changing, len)
    verify(tuple(x.encode("ascii") for x in repeated + changing), bytes.upper)

    # Exact block replay and a rotation of an initially unique block.
    block = tuple(range(-256, 256))
    verify(block + block + block[17:] + block[:17] + block, abs)
    verify(("upper hall",) * 1153, str.upper)
    verify(("upper hall",) * 1153, str.lower)
    for n in (1, 127, 128, 511, 512, 513, 1025):
        verify(tuple(i % 4 for i in range(n)), lambda i: (None, False, 0, 7)[i])

    # Distinct equal-hash integers, plus enough changing keys for table resets.
    verify(tuple((i % 17 - 8) * hash_info.modulus for i in range(1290)), lambda x: -x)
    verify(tuple(512 * b + (256 if i == 0 else i) for b in range(12)
                 for i in range(512)), lambda x: x % 97)

    for other in (True, 1.0, Object(), {}, Label("Q"), Number(1), Tag(b"Q")):
        fallback((1,) * 1536 + (other,))
        fallback((other,) * 600)
    fallback((1,) * 1536 + ("1", b"1"))
    fallback(("Q",) * 1024 + (b"Q",))
    fallback(("Q",) * 1024 + (Label("Q"),))
    fallback((b"Q",) * 1024 + (Tag(b"Q"),))
    fallback((True, 1, 1.0, False, 0, {}, [], Object()) * 100)

    for exception in (StopIteration, KeyError, ValueError):
        expect_error((1, 2, 3), 2, exception)
        expect_error(tuple(range(600)), 550, exception)
        expect_error((7,) * 512, 7, exception)
        expect_error((0, 1) * 256, 1, exception)
        expect_error((0, 1) * 256 + (0, 2) * 256, 2, exception)


if __name__ == "__main__":
    main()
