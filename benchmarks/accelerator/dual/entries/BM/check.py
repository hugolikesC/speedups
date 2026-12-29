"""Differential checks and callback trace checks without timing."""

import candidate


def identity(value):
    return value


def same(left, right):
    kind = type(left)
    assert kind is type(right)
    if kind is tuple:
        assert len(left) == len(right)
        for a, b in zip(left, right):
            same(a, b)
    elif kind is float:
        assert left.hex() == right.hex()
    elif kind is not Token:
        assert left == right


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    same(candidate.run(prepare, finish, items), expected)


def hand():
    def sheets(labels):
        return (labels + 9) // 10

    def plan(count):
        return f"Print {10 * count} labels"

    items = (6, 10, 11, 6, 22)
    expected = ("Print 10 labels", "Print 10 labels", "Print 20 labels",
                "Print 10 labels", "Print 30 labels")
    same(candidate.run(sheets, plan, ()), ())
    same(candidate.run(sheets, plan, (11,)), ("Print 20 labels",))
    same(candidate.run(sheets, plan, items * 12), expected * 12)
    same(candidate.run(identity, identity, items * 12), items * 12)

    # Verify that a shared intermediate still installs the new source key.
    trace = []

    def first(x):
        trace.append(("prepare", x))
        return sheets(x)

    def second(x):
        trace.append(("finish", x))
        return plan(x)

    same(candidate.run(first, second, items * 5), expected * 5)
    assert trace == [("prepare", 6), ("finish", 1), ("prepare", 10),
                     ("prepare", 11), ("finish", 2), ("prepare", 22), ("finish", 3)]


def forbidden(*args):
    raise AssertionError("ineligible value was inspected")


class TrapType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class TrapInt(int, metaclass=TrapType):
    __eq__ = __ne__ = __mod__ = __hash__ = __int__ = __bool__ = bit_length = forbidden


class TrapText(str, metaclass=TrapType):
    __eq__ = __ne__ = __hash__ = __str__ = __len__ = forbidden


class TrapBytes(bytes, metaclass=TrapType):
    __eq__ = __ne__ = __hash__ = __bytes__ = __len__ = forbidden


class Token(metaclass=TrapType):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __bool__ = __repr__ = __str__ = __getattribute__ = forbidden


def describe(x):
    kind = type(x)
    if kind is TrapInt:
        return "derived integer"
    if kind is TrapText:
        return "derived text"
    if kind is TrapBytes:
        return "derived bytes"
    if kind is Token:
        return "token"
    return x


def mixed():
    choices = (0, False, -0.0, 0.0, 1, True, 1.0, 1j, None, "", b"", "a", b"a",
               TrapInt(0), TrapText("a"), TrapBytes(b"a"), Token(), ("a",))
    compare(identity, describe, choices * 90)
    compare(lambda i: choices[i % len(choices)], describe, tuple(range(1500)))
    compare(identity, lambda x: Token(), (7, 8, 9) * 80)
    compare(identity, identity, (Token(),) * 100)

    # Even a run of the same unsupported value must visit both functions.
    events = []

    def prepare(x):
        events.append("p")
        return x

    def finish(x):
        events.append("f")
        return False

    for item in (None, False, -0.0, (), TrapInt(3), TrapText("a"), TrapBytes(b"a"), Token()):
        events.clear()
        same(candidate.run(prepare, finish, (item,) * 65), (False,) * 65)
        assert events == ["p", "f"] * 65


def traffic():
    distinct = tuple(range(10001))
    compare(lambda x: 3 * x, lambda x: x - 9, distinct)
    outputs = (None, False, 0, "", b"", True, 1, ("a", 2))
    compare(lambda x: x % len(outputs), outputs.__getitem__, distinct)
    hot = (7, 4, 9, 4, 7) * 500
    compare(lambda x: x % 27, str, distinct + hot + distinct[::-1] + hot)
    compare(len, lambda n: n + 7, ("x", "abc", "yz", "abc") * 512)
    compare(bytes.upper, len, (b"q", b"Q", b"x", b"zzz") * 512)

    assert hash(-1) == hash(-2)
    # Differences of 257 also force replacements in a full-sized table.
    aliases = (0, 257, -257, 514, -1, -2, 1 << 533, -(1 << 533), 0)
    compare(identity, identity, aliases * 64)
    compare(lambda x: aliases[x % len(aliases)], identity, distinct)

    limits = (1 << 8191, -(1 << 8192), "x" * 1024, "y" * 1025,
              b"x" * 1024, b"y" * 1025, "\U0001f3a8" * 1024)
    compare(lambda x: limits[x % len(limits)], identity, distinct[:512])
    compare(identity, identity, limits * 64)


def fail_at(size, bad, stage, error_type):
    trace = []
    error = error_type("callback failure")

    def call(name, x):
        trace.append((name, x))
        if x == bad and name == stage:
            raise error
        return x

    try:
        candidate.run(lambda x: call("prepare", x), lambda x: call("finish", x),
                      tuple(range(size)))
    except Exception as caught:
        if error_type is StopIteration:
            assert type(caught) is RuntimeError
        else:
            assert caught is error
    else:
        raise AssertionError("callback error was lost")

    wanted = [(name, x) for x in range(bad) for name in ("prepare", "finish")]
    wanted.append(("prepare", bad))
    if stage == "finish":
        wanted.append(("finish", bad))
    assert trace == wanted


def main():
    hand()
    mixed()
    traffic()
    for error_type in (StopIteration, KeyError, ValueError):
        for stage in ("prepare", "finish"):
            for size, bad in ((1, 0), (20, 5), (100, 32), (300, 255), (300, 259)):
                fail_at(size, bad, stage, error_type)


if __name__ == "__main__":
    main()
