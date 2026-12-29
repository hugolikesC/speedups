"""Functional checks for ordered preparation and reuse."""

from candidate import run


def identity(x):
    return x


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    actual = run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(got) is type(want) and got == want
               for got, want in zip(actual, expected))


def examples():
    # Twelve units fit in a case. Different order quantities share a label.
    quantities = (1, 12, 13, 24, 25, 48, 12, 0, 18, 36)
    result = run(lambda x: (x + 11) // 12, lambda n: f"Cases {n}", quantities)
    assert result == ("Cases 1", "Cases 1", "Cases 2", "Cases 2", "Cases 3",
                      "Cases 4", "Cases 1", "Cases 0", "Cases 2", "Cases 3")
    compare(identity, identity, ())
    compare(identity, identity, (None,))
    compare(identity, identity, (b"label",) * 12001)
    compare(lambda x: -x, str, tuple(range(-5031, 6204)))
    compare(len, str, ("blue", "ivory", "gold", "blue") * 2701)
    compare(bytes.upper, bytes.lower, (b"navy", b"mint", b"Mint") * 3701)
    assert hash(-1) == hash(-2)
    compare(identity, lambda x: x * 7, (-1, -2, -1, 2 ** 120, 0, -2) * 21)

    # A repeated first block begins exactly where a direct stretch could start.
    started = []

    def convert(x):
        started.append(x)
        return -x

    cycle = tuple(range(8)) * 19
    assert run(convert, identity, cycle) == tuple(-x for x in cycle)
    assert started == list(range(8))
    compare(identity, identity, tuple(range(8)) + (b"0", "0", True) * 17)

    # Keep both tables active across a full replacement.
    pairs = tuple(i // 2 for i in range(11000))
    compare(lambda x: 1 - x, str, pairs + pairs[:31] + pairs[-32:])
    cold = tuple(range(3000))
    busy = (43, 72, 58, 43) * 2001
    compare(lambda x: x % 8303, str, cold + busy + cold[::-1] + busy)

    finished = []
    replies = (None, False, 0, 1, True, b"green", "green")

    def paint(index):
        finished.append(index)
        return replies[index]

    items = tuple(range(10003))
    actual = run(lambda x: x % 7, paint, items)
    assert finished == list(range(7))
    assert len(actual) == len(items)
    for x, reply in zip(items, actual):
        expected = replies[x % 7]
        assert type(reply) is type(expected) and reply == expected
    assert run(identity, lambda x: x + 1, busy) == tuple(x + 1 for x in busy)
    assert run(identity, lambda x: x - 1, busy) == tuple(x - 1 for x in busy)


def forbidden(*args):
    raise AssertionError("non-primitive was inspected")


class HostileType(type):
    __hash__ = __eq__ = __ne__ = __bool__ = __repr__ = forbidden


class Foreign(metaclass=HostileType):
    __hash__ = __eq__ = __ne__ = __bool__ = __str__ = __repr__ = forbidden
    __lt__ = __iter__ = __int__ = __bytes__ = forbidden


class Unhashable(Foreign):
    __hash__ = None


class Number(int, metaclass=HostileType):
    __hash__ = __eq__ = __ne__ = __int__ = __bool__ = forbidden


class Word(str, metaclass=HostileType):
    __hash__ = __eq__ = __ne__ = __str__ = __bool__ = forbidden


class Block(bytes, metaclass=HostileType):
    __hash__ = __eq__ = __ne__ = __bytes__ = __bool__ = forbidden


def tag(x):
    for i, kind in enumerate((Foreign, Unhashable, Number, Word, Block, bool,
                              float, tuple, type(None), int, str, bytes)):
        if type(x) is kind:
            return i
    raise AssertionError("unknown fixture")


def unusual_values():
    opaque = (Foreign(), Unhashable(), Number(1), Word("a"), Block(b"a"),
              True, False, 1.0, (0,), None)
    events = []

    def start(x):
        events.append(("start", tag(x)))
        return x

    def end(x):
        events.append(("end", tag(x)))
        return tag(x)

    inputs = opaque * 89
    assert run(start, end, inputs) == tuple(tag(x) for x in inputs)
    assert events == [(phase, tag(x)) for x in inputs for phase in ("start", "end")]

    mixed = (1, 1, True, 1.0, "a", b"a", 0, False, *opaque, "a", b"a") * 301
    compare(identity, tag, mixed)
    compare(lambda i: mixed[i], tag, tuple(range(len(mixed))))
    compare(identity, tag, (1,) * 4200 + opaque + (1,) * 200)
    compare(identity, tag, tuple(range(8)) + (Number(0),) + opaque)
    compare(identity, tag, (Word("a"),) * 100)
    compare(lambda x: "x" if x % 2 else b"x", tag, tuple(range(800)))
    token = Unhashable()
    answers = run(lambda x: x % 2, lambda x: token, tuple(range(601)))
    assert len(answers) == 601 and all(answer is token for answer in answers)


def failures(items, bad, transform, expected):
    # The expected trace ends exactly at the failing callback, including
    # cases where a nested map would otherwise swallow StopIteration.
    for failing in ("prepare", "finish"):
        for error in (KeyError("callback"), ValueError("callback"), StopIteration()):
            seen = []

            def prepare(x):
                seen.append(("prepare", x))
                if failing == "prepare" and x == bad:
                    raise error
                return transform(x)

            def finish(y):
                seen.append(("finish", y))
                if failing == "finish" and y == bad:
                    raise error
                return y

            try:
                run(prepare, finish, items)
            except (KeyError, ValueError, RuntimeError) as raised:
                if type(error) is StopIteration:
                    assert type(raised) is RuntimeError
                else:
                    assert raised is error
            else:
                raise AssertionError("lost callback failure")
            assert seen == expected[:expected.index((failing, bad)) + 1]


def ordered_errors():
    def both(xs):
        return [(phase, x) for x in xs for phase in ("prepare", "finish")]

    failures((7, 8, 9), 8, identity, both((7, 8)))
    failures((4,) * 50, 4, identity, both((4,)))
    failures(tuple(range(100)), 5, identity, both(range(6)))
    failures(tuple(range(100)), 14, identity, both(range(15)))
    failures(tuple(range(39)), 38, identity, both(range(39)))
    failures((1, 2) * 5 + (3, 4, 5), 4, identity, both((1, 2, 3, 4)))
    prefix = both((0, 1)) + [("prepare", i) for i in range(2, 8)]
    failures(tuple(range(100)), 12, lambda x: x % 2 if x < 8 else x,
             prefix + both(range(8, 13)))


if __name__ == "__main__":
    examples()
    unusual_values()
    ordered_errors()
    print("PASS ordered maps, exact types, bounded reuse, hostile objects and errors")
