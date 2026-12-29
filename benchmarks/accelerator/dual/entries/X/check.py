"""Ordering, type safety and reuse checks for two-stage evaluation."""

import sys

import candidate


def same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want)
        assert got == want


def example():
    # A material schedule has separate part numbers for each surface finish.
    records = (b"matte/001", b"gloss/002", b"matte/003")
    expected = ("MATTE", "GLOSS", "MATTE")
    seen = []

    def prepare(record):
        return record.partition(b"/")[0]

    def finish(code):
        seen.append(code)
        return code.decode("ascii").upper()

    same(candidate.run(prepare, finish, ()), ())
    same(candidate.run(prepare, finish, records[:1]), expected[:1])
    same(candidate.run(prepare, finish, records), expected)
    many = tuple(code + b"/%05d" % i
                 for i, code in enumerate((b"matte", b"gloss", b"matte") * 3500))
    assert len(set(many)) == len(many)
    for _ in range(2):
        seen.clear()
        same(candidate.run(prepare, finish, many), expected * 3500)
        assert seen == [b"matte", b"gloss"]


def identity(x):
    return x


def numeric(x):
    if x == 0:
        return None
    if x == 1:
        return False
    return 2 * x - 4


def streams():
    modulus = sys.hash_info.modulus
    collisions = (0, 0, modulus, -modulus, 2 * modulus, -1, -2, 1, 2, 1 << 300)
    unique = tuple(range(12345))
    # Reuse starts immediately, then enough different keys arrive to clear twice.
    turnover = (1, 1) + unique + (0, 1, 2, 3) * 1000
    for items in (unique, collisions * 200, (1,) * 12000, turnover,
                  unique + collisions * 21, (0, 0, 1, 2) * 3000):
        same(candidate.run(identity, numeric, items), tuple(map(numeric, items)))
    for n in (0, 1, 2, 15, 16, 17, 31, 64, 127, 128):
        items = tuple("panel-" + str(i) for i in range(n))
        same(candidate.run(identity, str.upper, items), tuple(map(str.upper, items)))
    same(candidate.run(identity, str.upper, ("ok", "ok", "abc") * 300),
         ("OK", "OK", "ABC") * 300)


def forbidden(*args, **kwargs):
    raise AssertionError("unexpected inspection")


class GuardType(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Locked(metaclass=GuardType):
    __slots__ = ()
    __hash__ = __eq__ = __ne__ = __lt__ = __bool__ = forbidden
    __repr__ = __str__ = __getattribute__ = forbidden


class Unhashable:
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = forbidden


class OddInt(int):
    __eq__ = __ne__ = __hash__ = forbidden


class OddStr(str):
    __eq__ = __ne__ = __hash__ = forbidden


class OddBytes(bytes):
    __eq__ = __ne__ = __hash__ = forbidden


class OpaqueIdentity:
    __getattribute__ = forbidden

    def __call__(self, value):
        return value


def mixed():
    opaque = OpaqueIdentity()
    # A one-off integer comes before recurring bytes. The equal spelling
    # as text must survive both the initial dictionary and the later lookup.
    trace = []

    def echo(value):
        trace.append(value)
        return value

    start = (5, b"r", "r", 1, True, b"r")
    more = (b"r",) * 128 + ("r",)
    same(candidate.run(opaque, echo, start + more), start + more)
    same(tuple(trace), start[:-1] + ("r",))
    unknown = (Locked(), Unhashable(), OddInt(1), OddStr("r"), OddBytes(b"r"),
               1.0, True, False, None, (Unhashable(),))
    # The first eligible type varies. Equal text and bytes can share a hash.
    for first in (1, "r", b"r"):
        other = (1, "r", b"r", 0) + unknown
        inputs = (Locked(), first, first) + other * 32
        visits = []

        def classify(key):
            t = type(key)
            if t is int or t is str or t is bytes:
                return key
            visits.append(t)
            return None

        answer = candidate.run(opaque, classify, inputs)
        expected = (None, first, first) + ((1, "r", b"r", 0) + (None,) * len(unknown)) * 32
        same(answer, expected)
        assert len(visits) == 1 + 32 * len(unknown)
    untouched = candidate.run(opaque, opaque, unknown * 30)
    assert all(type(x) is type(y) for x, y in zip(untouched, unknown * 30))
    assert len(untouched) == 30 * len(unknown)
    outputs = candidate.run(identity, lambda _: Locked(), (1, 1, 2) * 50)
    assert len(outputs) == 150 and all(type(x) is Locked for x in outputs)


def failure_case(items, stage, bad, failure):
    events = []

    def prepare(x):
        events.append(("prepare", x))
        if stage == "prepare" and x == bad:
            raise failure
        return x

    def finish(x):
        events.append(("finish", x))
        if stage == "finish" and x == bad:
            raise failure
        return x

    expected = []
    completed = set()
    for key in items:
        expected.append(("prepare", key))
        if stage == "prepare" and key == bad:
            break
        if key not in completed:
            expected.append(("finish", key))
            if stage == "finish" and key == bad:
                break
            completed.add(key)
    try:
        candidate.run(prepare, finish, items)
    except Exception as error:
        if type(failure) is StopIteration:
            assert type(error) is RuntimeError
        else:
            assert error is failure
    else:
        raise AssertionError("lost a callback error")
    assert events == expected


def failures():
    distinct = tuple(range(128))
    warm = (0,) + distinct
    rollover = (0,) + tuple(range(4100))
    for items, key in ((distinct[:4], 1), (distinct, 0), (distinct, 3),
                       (distinct, 103), (distinct, 127), (warm, 3), (warm, 127),
                       (rollover, 4096)):
        for stage in ("prepare", "finish"):
            for error in (StopIteration, KeyError, ValueError, TypeError):
                failure_case(items, stage, key, error("callback failure"))


if __name__ == "__main__":
    example()
    streams()
    mixed()
    failures()
    print("Passed examples, distinct and repeated streams, collisions, types and errors.")
