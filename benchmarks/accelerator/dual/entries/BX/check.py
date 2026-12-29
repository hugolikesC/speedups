"""Check both levels against a fresh calculation and an ordered call trace."""

from itertools import product
from sys import hash_info

import candidate


def check(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    result = candidate.run(prepare, finish, items)
    assert type(result) is tuple and len(result) == len(items)
    for got, want in zip(result, expected):
        assert type(got) is type(want) and got == want


def example():
    # Serial numbers start at zero and each box holds twelve pieces.
    pieces = (0, 11, 12, 23, 24, 0, 36, 22)
    wanted = ("Box 001", "Box 001", "Box 002", "Box 002",
              "Box 003", "Box 001", "Box 004", "Box 002")
    result = candidate.run(lambda x: x // 12, lambda box: f"Box {box + 1:03d}",
                           pieces * 4)
    assert result == wanted * 4


def forbid(*args, **kwargs):
    raise AssertionError("unexpected operation on an opaque object")


class Meta(type):
    __hash__ = __eq__ = __ne__ = forbid


class Opaque(metaclass=Meta):
    __slots__ = ()
    __hash__ = None
    __bool__ = __eq__ = __ne__ = __repr__ = __getattribute__ = forbid


class Number(int, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __bool__ = __int__ = forbid


class Text(str, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __bool__ = __str__ = forbid


class Blob(bytes, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __bool__ = __bytes__ = forbid


class Identity:
    __getattribute__ = forbid

    def __call__(self, value):
        return value


def tagged(x):
    kind = type(x)
    if kind is int:
        return "integer"
    if kind is str:
        return "text"
    if kind is bytes:
        return "bytes"
    if kind is bool:
        return "boolean"
    if kind is float:
        return x.hex()
    return "opaque"


def mixed():
    inaccessible = (Opaque(), Number(1), Text("a"), Blob(b"a"), (Opaque(),))
    pattern = (1, 1, True, 1.0, "a", b"a", False, 0, 0.0, -0.0) + inaccessible
    items = pattern * 17
    check(Identity(), tagged, items)
    check(lambda i: pattern[i % len(pattern)], tagged, tuple(range(271)))
    # No value inside an ineligible type can authorize reuse at either level.
    trace = []

    def visit(x):
        trace.append(type(x))
        return x

    values = inaccessible * 25
    actual = candidate.run(visit, visit, values)
    assert len(trace) == 2 * len(values)
    assert type(actual) is tuple and len(actual) == len(values)
    for i, x in enumerate(values):
        assert type(actual[i]) is trace[2 * i] is trace[2 * i + 1] is type(x)
    # A hit may itself carry an unhashable or otherwise opaque final answer.
    carried = candidate.run(Identity(), lambda x: Opaque(), (1, 2, 1) * 25)
    assert len(carried) == 75 and all(type(x) is Opaque for x in carried)


def order():
    events = []

    def prepare(x):
        events.append(("prepare", x))
        return x // 10

    def finish(y):
        events.append(("finish", y))
        return 100 * y

    # The intervening input hit supplies 100. The next intermediate hit
    # must still point to 200, even though it is no longer the last output.
    result = candidate.run(prepare, finish, (10, 20, 10, 21) * 8)
    assert result == (100, 200, 100, 200) * 8
    assert events == [("prepare", 10), ("finish", 1), ("prepare", 20),
                      ("finish", 2), ("prepare", 21)]

    calls = []

    def emit(x):
        calls.append(x)
        return x + 2

    keys = tuple(range(8192))
    assert candidate.run(lambda x: x % 4096, emit, keys) == tuple(range(2, 4098)) * 2
    assert calls == list(range(4096))
    calls.clear()
    assert candidate.run(emit, Identity(), keys[:4096] * 2) == tuple(range(2, 4098)) * 2
    assert calls == list(range(4096))
    calls.clear()
    runs = candidate.run(lambda x: x // 256, emit, keys)
    assert runs == tuple(i // 256 + 2 for i in keys)
    assert calls == list(range(32))

    # Vary the placement of input hits between consecutive intermediate hits.
    # The first two keys deliberately prepare to the same integer.
    for tail in product(range(4), repeat=4):
        batch = ((0, 1, 0) + tail) * 3
        check(lambda x: x // 2, lambda x: (False, 0)[x], batch)


def errors(items):
    for stage in ("prepare", "finish"):
        for failure in (StopIteration("stop"), KeyError("missing"), ValueError("bad")):
            events = []

            def visit(name, value):
                events.append((name, value))
                if name == stage and value == -1:
                    raise failure
                return value

            try:
                candidate.run(lambda x: visit("prepare", x),
                              lambda y: visit("finish", y), items)
            except Exception as exc:
                if type(failure) is StopIteration:
                    assert type(exc) is RuntimeError
                else:
                    assert exc is failure
            else:
                raise AssertionError("missing callback exception")
            assert events[-1] == (stage, -1)
            assert events.count((stage, -1)) == 1
            assert all(x != -2 for _, x in events)


def main():
    assert candidate.run(forbid, forbid, ()) == ()
    assert candidate.run(Identity(), Identity(), (42,)) == (42,)
    example()
    mixed()
    order()
    for items in ((-1,), (1, -1, -2), (1, 2) * 19 + (-1, -2),
                  tuple(range(32)) + (-1, -2), tuple(range(35)) + (-1,)):
        errors(items)

    values = tuple(range(12571))
    check(lambda x: -x, lambda y: y * y + 3, values)
    check(lambda x: x % 127, lambda y: (None, False, 0, "", b"")[y % 5], values)
    check(lambda x: str(x // 5), lambda y: y.encode("ascii"), values)
    check(lambda x: bytes((x % 223,)), lambda y: y.hex(), values)
    modulus = hash_info.modulus
    collision = tuple(i * modulus for i in range(-30, 31)) + (-1, -2)
    check(Identity(), lambda x: x + 41, collision * 33)
    check(lambda x: collision[x % len(collision)], lambda v: v - 3, values)

    # Fill all three tables together, compact, revisit and change the callback.
    mixed_keys = tuple(v for i in range(2500) for v in (i, str(i), str(i).encode()))
    batch = (0, 0) + mixed_keys + mixed_keys[::-1]
    check(Identity(), tagged, batch)
    check(Identity(), Identity(), batch)


if __name__ == "__main__":
    main()
