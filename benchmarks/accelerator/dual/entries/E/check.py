"""Ordered reuse checks. Run with Python's -bb flag."""

import sys

import candidate


def same(result, expected):
    assert type(result) is tuple and len(result) == len(expected)
    for actual, wanted in zip(result, expected):
        assert type(actual) is type(wanted) and actual == wanted


def identity(value):
    return value


def check_labels():
    tickets = ("001 oak", "002 MAPLE", "003 Oak", "004 oak")
    prepare = lambda ticket: ticket.split()[1].lower()
    finish = lambda wood: (wood.title() + " panel").encode("ascii")
    same(candidate.run(prepare, finish, tickets),
         (b"Oak panel", b"Maple panel", b"Oak panel", b"Oak panel"))
    same(candidate.run(prepare, finish, tickets[:1]), (b"Oak panel",))
    same(candidate.run(forbidden, forbidden, ()), ())


def count_finishes(items, prepare):
    calls = []

    def finish(x):
        calls.append(x)
        return x * x + 1

    result = candidate.run(prepare, finish, items)
    same(result, tuple(x * x + 1 for x in map(prepare, items)))
    return len(calls)


def check_reuse():
    assert count_finishes(tuple(range(35000)), identity) == 35000
    assert count_finishes((7,) * 9000, identity) == 1
    assert count_finishes((3, 5, 9) * 3000, identity) == 3
    assert count_finishes(tuple(range(9000)), lambda i: i % 19) == 19
    # Unseen values begin to recur after a long stretch of distinct keys.
    def late(i):
        return i if i < 16000 else -1 - i % 23

    # Up to seven misses precede the first retained key. One full cycle
    # brings its next use, and the next cycle fills any remaining gaps.
    assert count_finishes(tuple(range(24000)), late) <= 16000 + 7 + 2 * 23
    # Only one late key recurs. Its phase must meet an admission within
    # 61 occurrences at any shorter period, before a capacity reset.
    for gap in range(2, 61):
        stream = tuple(range(200)) + tuple(
            -1 if i % gap == 0 else i + 200 for i in range(70 * gap))
        assert count_finishes(stream, identity) <= len(stream) - 70 + 61

    # A new run can be served even if its first occurrence was never admitted.
    assert count_finishes(tuple(range(37)) + (100,) * 6000, identity) == 38
    # Separate calls must not share answers.
    assert count_finishes((7, 7), identity) == 1
    modulus = sys.hash_info.modulus
    keys = (-1, -2) + tuple(i * modulus for i in range(90))
    assert len(set(map(hash, keys))) == 2
    count_finishes(keys + keys[::-1] + keys, identity)


def forbidden(*args, **kwargs):
    raise AssertionError("inspected opaque data")


class Sealed(type):
    __eq__ = __ne__ = __hash__ = __bool__ = __getattribute__ = forbidden


class Opaque(metaclass=Sealed):
    __slots__ = ()
    __eq__ = __ne__ = __hash__ = __bool__ = __getattribute__ = forbidden
    __str__ = __bytes__ = __int__ = __repr__ = __index__ = forbidden


class IntLike(Opaque, int):
    __slots__ = ()


class TextLike(Opaque, str):
    __slots__ = ()


class BytesLike(Opaque, bytes):
    __slots__ = ()


class Unhashable(Opaque):
    __slots__ = ()
    __hash__ = None


def check_types():
    objects = (Opaque(), Unhashable(), IntLike(1), TextLike("a"), BytesLike(b"a"),
               True, False, 1.0, 1 + 0j, None)
    values = tuple(x for x in objects for _ in range(3))
    calls = []

    def record(x):
        calls.append(type(x))
        return x

    result = candidate.run(record, record, values)
    assert type(result) is tuple and len(result) == len(values)
    assert len(calls) == 2 * len(values)
    assert all(got is want for got, want in zip(result, values))

    mixed = (0, False, 1, True, 1.0, "", b"", "ab", b"ab", 0.0, None, -1, -2)
    same(candidate.run(identity, identity, mixed * 4), mixed * 4)
    # Exercise all three dictionaries through multiple capacity resets.
    stream = tuple(x for i in range(9500) for x in (i, "ab", i, b"ab"))
    same(candidate.run(identity, identity, stream), stream)
    hidden = Unhashable()
    answers = candidate.run(identity, lambda x: hidden if x else None, (0, 1, 0, 1))
    assert len(answers) == 4
    assert answers[0] is answers[2] is None and answers[1] is answers[3] is hidden


def check_errors():
    for items in ((0, 1, 2, 4, 5), (4,)):
        for phase in ("prepare", "finish"):
            for error in (StopIteration("end"), KeyError("unknown"), ValueError("bad")):
                seen = []

                def prepare(x):
                    seen.append(("p", x))
                    if phase == "prepare" and x == 4:
                        raise error
                    return x // 2

                def finish(x):
                    seen.append(("f", x))
                    if phase == "finish" and x == 2:
                        raise error
                    return x

                try:
                    candidate.run(prepare, finish, items)
                except Exception as caught:
                    if type(error) is StopIteration:
                        assert type(caught) is RuntimeError and caught.__cause__ is error
                    else:
                        assert caught is error
                else:
                    raise AssertionError("callback error was lost")
                expected = [] if len(items) == 1 else [
                    ("p", 0), ("f", 0), ("p", 1), ("p", 2), ("f", 1)]
                expected.append(("p", 4))
                if phase == "finish":
                    expected.append(("f", 2))
                assert seen == expected


if __name__ == "__main__":
    check_labels()
    check_reuse()
    check_types()
    check_errors()
    print("PASS ordered reuse, late repeats, mixed and hostile values, errors")
