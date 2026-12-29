"""Deterministic differential and callback-order tests."""

import candidate


def compare(prepare, finish, items, expected=None):
    if expected is None:
        expected = tuple(finish(prepare(x)) for x in items)
    actual = candidate.run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for x, y in zip(actual, expected):
        assert type(x) is type(y) and x == y


def forbidden(*args):
    raise AssertionError("opaque object used as a key or inspected")


class StrictMeta(type):
    __hash__ = __eq__ = forbidden


class Token(metaclass=StrictMeta):
    __slots__ = ()
    __hash__ = __eq__ = __ne__ = __repr__ = __bool__ = forbidden


class Code(str):
    __hash__ = __eq__ = __ne__ = forbidden


class Count(int):
    __hash__ = __eq__ = __ne__ = forbidden


class Blob(bytes):
    __hash__ = __eq__ = __ne__ = forbidden


class Unhashable:
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = forbidden


def mixed():
    choices = (1, True, 1.0, "a", b"a", None, Code("a"), Count(1), Blob(b"a"),
               Unhashable(), Token(), (Token(),))
    types = tuple(map(type, choices))
    outputs = (0, False, 1, None, False, "empty", 9, 10, 11, 12, 13, 14)
    calls = [0] * len(choices)

    def distinguish(x):
        i = next(i for i, cls in enumerate(types) if type(x) is cls)
        calls[i] += 1
        return outputs[i]

    compare(lambda x: x, distinguish, choices * 64, outputs * 64)
    for i in (1, 2, 5, 6, 7, 8, 9, 10, 11):
        assert calls[i] == 64

    # An exception to the sampled type appears at the last position.
    compare(lambda x: x, distinguish, (1,) * 255 + (Count(1),), (0,) * 255 + (10,))
    compare(lambda x: choices[x % len(choices)], distinguish,
            tuple(range(768)), outputs * 64)
    opaque = candidate.run(lambda x: x % 2, lambda v: Token(), tuple(range(512)))
    assert len(opaque) == 512 and all(type(x) is Token for x in opaque)
    # Equal bytes and text can share a hash. Grouped blocks must stay separate.
    grouped = ("a",) * 512 + (b"a",) * 512 + ("a",) * 256
    compare(lambda x: x, distinguish, grouped, (None,) * 512 + (False,) * 512 + (None,) * 256)


def traffic():
    ids = tuple(range(11000))
    compare(int, lambda v: v * 7, ids)
    compare(lambda x: x // 11, str, ids)
    compare(lambda x: x % 5, lambda v: v + 8, ids)
    compare(lambda x: x % 5, lambda v: v + 9, ids)
    compare(str.upper, len, ("tray", "panel", "shelf") * 1400)
    compare(bytes.upper, bytes.lower, (b"rib",) * 1000)
    raw_visits = []

    def upper(text):
        raw_visits.append(text)
        return text.upper()

    full = ("x", "yy", "zzz", "yy") * 64
    subset = ("yy", "x") * 128
    compare(upper, len, full + subset, (1, 2, 3, 2) * 64 + (2, 1) * 128)
    assert raw_visits == ["x", "yy", "zzz"]
    assert hash(-1) == hash(-2)
    compare(int, lambda v: v * 3, (-2, -1, 0, 2**101) * 160)
    compare(lambda x: (-1, -2)[x % 2], int, ids[:512])

    # Early hits allow enough distinct admissions to exercise a full reset.
    compare(lambda x: x + 1 if x % 256 == 0 else x, str, ids[:6000])

    # All inputs are unique. Repetition starts inside a direct stretch.
    seen = []
    finished = []

    def prepare(x):
        seen.append(x)
        return x if x < 128 else -1

    def finish(x):
        finished.append(x)
        return x + 1

    compare(prepare, finish, ids, tuple(range(1, 129)) + (0,) * (len(ids) - 128))
    assert tuple(seen) == ids and tuple(finished[:128]) == ids[:128]
    assert 0 < finished.count(-1) < len(ids) - 128


def faults():
    for items, pos in (((0,), 0), ((0, 1, 2), 2), (tuple(range(300)), 5),
                       (tuple(range(300)), 16), (tuple(range(300)), 95),
                       (tuple(range(300)), 96), (tuple(range(300)), 299),
                       (tuple(range(6)) * 20, 4)):
        for stage in ("prepare", "finish"):
            for error in (StopIteration, KeyError, ValueError):
                log = []

                def step(name, value):
                    log.append((name, value))
                    if name == stage and value == pos:
                        raise error("callback error")
                    return value

                try:
                    candidate.run(lambda v: step("prepare", v), lambda v: step("finish", v), items)
                except Exception as exc:
                    assert type(exc) is (RuntimeError if error is StopIteration else error)
                else:
                    raise AssertionError("failure was lost")
                expected = [(s, i) for i in range(pos) for s in ("prepare", "finish")]
                expected.append(("prepare", pos))
                if stage == "finish":
                    expected.append(("finish", pos))
                assert log == expected


if __name__ == "__main__":
    compare(forbidden, forbidden, (), ())
    compare(int, str, (42,), ("42",))
    # Four print runs, with each tray holding six cards.
    compare(lambda s: int(s.split()[1]), lambda n: (n + 5) // 6,
            ("A 7", "B 12", "C 7", "D 0"), (2, 2, 2, 0))
    mixed()
    traffic()
    faults()
    print("PASS values, types, mixed inputs, late reuse, callback order and errors")
