"""Functional and ordering checks. No external data required."""

import sys

import candidate


def identity(value):
    return value


def forbidden(*args):
    raise AssertionError("unwanted operation on an opaque value")


class GuardedType(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Opaque(metaclass=GuardedType):
    __hash__ = None
    __eq__ = __ne__ = __str__ = __repr__ = __bool__ = forbidden
    __bytes__ = __int__ = __lt__ = __getattribute__ = forbidden


class Count(int):
    __hash__ = __eq__ = __ne__ = __bool__ = __str__ = forbidden


class Word(str):
    __hash__ = __eq__ = __ne__ = __bool__ = __str__ = forbidden


class Buffer(bytes):
    __hash__ = __eq__ = __ne__ = __bool__ = __bytes__ = forbidden


def check_values(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        kind = type(want)
        assert type(got) is kind
        if kind is int or kind is bytes or kind is str:
            assert got == want
        else:
            assert got is want


def basic_cases():
    def pages(ticket):
        return int(ticket.split(b"/")[1])

    def sheets(count):
        return (count + 1) // 2

    tickets = (b"A/7", b"B/8", b"C/7", b"D/2", b"A/7")
    check_values(candidate.run(pages, sheets, tickets), (4, 4, 4, 1, 4))
    check_values(candidate.run(forbidden, forbidden, ()), ())
    check_values(candidate.run(identity, identity, (False,)), (False,))
    for n in (1, 32, 63, 64, 65, 257, 1024, 8193):
        stream = tuple(range(n))
        trace = []

        def first(x):
            trace.append(("p", x))
            return x + 1

        def second(x):
            trace.append(("f", x))
            return -x

        check_values(candidate.run(first, second, stream), tuple(-x - 1 for x in stream))
        assert trace == [event for i in stream for event in (("p", i), ("f", i + 1))]


def type_cases():
    hostile = (Count(1), Word("x"), Buffer(b"x"), Opaque(), True, False, 1.0, None)
    for objects in (hostile * 19, (Opaque(),) * 96):
        trace = []

        def first(x):
            trace.append("p")
            return x

        def second(x):
            trace.append("f")
            return x

        check_values(candidate.run(first, second, objects), objects)
        assert trace == ["p", "f"] * len(objects)

    mixed = (1, True, 0, False, "x", b"x", "y", b"y") + hostile
    values = mixed * 180
    check_values(candidate.run(identity, identity, values), values)
    check_values(candidate.run(values.__getitem__, identity, tuple(range(len(values)))), values)

    # Every cached answer can itself be an opaque object or a falsey value.
    answers = (Opaque(), None, False, 0, b"", "")
    inputs = tuple(range(len(answers))) * 100
    check_values(candidate.run(identity, answers.__getitem__, inputs), answers * 100)
    modulus = sys.hash_info.modulus
    collisions = (0, modulus, -modulus, 2 * modulus, -1, -2, 2**200) * 180
    check_values(candidate.run(identity, identity, collisions), collisions)
    check_values(candidate.run(collisions.__getitem__, identity,
                               tuple(range(len(collisions)))), collisions)


def reuse_cases():
    inputs = tuple(range(3600))
    for recurring in ((31, 32, 33), ("ax", "bx", "cx"), (b"ax", b"bx", b"cx")):
        prepared, finished = [], []

        def first(x):
            prepared.append(x)
            return recurring[x % 3]

        def second(x):
            finished.append(x)
            return x

        for _ in range(2):
            prepared.clear()
            finished.clear()
            check_values(candidate.run(first, second, inputs), recurring * 1200)
            assert prepared == list(inputs) and 0 < len(finished) < len(inputs)
            assert tuple(dict.fromkeys(finished)) == recurring
        finished.clear()
        check_values(candidate.run(second, identity, recurring * 1200), recurring * 1200)
        assert 0 < len(finished) < len(inputs)

    # Cross table capacity while maintaining repeated inputs or intermediates.
    pairs = tuple(i // 2 for i in range(18000))
    check_values(candidate.run(identity, identity, pairs), pairs)
    check_values(candidate.run(lambda i: i // 2, identity, tuple(range(len(pairs)))), pairs)

    changing = tuple(range(12100))
    mids = changing[:2100] + (b"tag",) * 3400 + changing[5500:7300] + ("tag",) * 4800
    check_values(candidate.run(mids.__getitem__, identity, changing), mids)
    check_values(candidate.run(identity, identity, mids[::-1]), mids[::-1])


def error_cases():
    for count, where, mode in ((4, 3, "direct"), (700, 4, "direct"),
                               (700, 90, "direct"), (700, 91, "raw"),
                               (700, 91, "middle")):
        for fail_prepare in (True, False):
            for error in (KeyError("callback"), StopIteration("halt"), ValueError("bad")):
                trace = []

                def first(x):
                    trace.append(("p", x))
                    if x == where and fail_prepare:
                        raise error
                    if x > where:
                        raise AssertionError("started the next item too soon")
                    return -1 if mode == "middle" and x < where else x

                def second(x):
                    trace.append(("f", x))
                    if x == where:
                        raise error
                    return x

                stream = tuple(0 if mode == "raw" and i < where else i for i in range(count))
                try:
                    candidate.run(first, second, stream)
                except Exception as caught:
                    if type(error) is StopIteration:
                        assert type(caught) is RuntimeError
                    else:
                        assert caught is error
                    assert trace[-1] == ("p" if fail_prepare else "f", where)
                else:
                    raise AssertionError("callback error lost")


if __name__ == "__main__":
    basic_cases()
    type_cases()
    reuse_cases()
    error_cases()
