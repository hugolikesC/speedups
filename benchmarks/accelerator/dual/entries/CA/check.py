"""Check stage order, type boundaries, cache rollover and first-call isolation."""

from sys import hash_info

import candidate


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    same(candidate.run(prepare, finish, items), expected)


def identity(x):
    return x


def forbidden(*args):
    raise AssertionError("unexpected inspection of an opaque value")


class GuardedType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=GuardedType):
    __slots__ = ()
    __getattribute__ = __repr__ = __str__ = __bool__ = forbidden
    __eq__ = __ne__ = __lt__ = __hash__ = __int__ = __bytes__ = forbidden


class BadInt(Opaque, int):
    __slots__ = ()


class BadText(Opaque, str):
    __slots__ = ()


class BadBytes(Opaque, bytes):
    __slots__ = ()


class Unhashable(Opaque):
    __slots__ = ()
    __hash__ = None


class PassThrough(Opaque):
    __slots__ = ()

    def __call__(self, x):
        return x


def tag(x):
    for i, kind in enumerate((int, str, bytes, bool, float, BadInt, BadText, BadBytes,
                              Opaque, Unhashable, tuple, type(None))):
        if type(x) is kind:
            return i
    raise AssertionError("unexpected value type")


def check_types():
    traps = (BadInt(1), BadText("x"), BadBytes(b"x"), Opaque(), Unhashable())
    mixed = (1, True, "x", b"x", 1, 1.0, False, 0, None, (traps[-1],)) + traps
    for batch in (mixed * 5, mixed[::-1] * 5, traps * 10, (b"x",) + mixed * 5):
        compare(PassThrough(), tag, batch)
    compare(lambda i: mixed[i % len(mixed)], tag, tuple(range(500)))
    # The cached output itself must never need equality, truth or a hash.
    opaque = candidate.run(identity, lambda x: Unhashable(), (1, 1, 2, 2, 1))
    assert type(opaque) is tuple and len(opaque) == 5
    assert all(type(x) is Unhashable for x in opaque)
    collision = tuple(5 + i * hash_info.modulus for i in range(32)) + (-1, -2)
    compare(identity, lambda x: x * 7, collision * 3)


def check_reuse():
    items = tuple(range(10000))
    compare(identity, lambda x: (x, -x), items)
    outputs = (None, False, 0, True, 1, "", b"")
    for encode in (identity, str, lambda x: str(x).encode("ascii")):
        seen = []

        def prepare(item):
            return encode(item % 7)

        def finish(value):
            seen.append(value)
            return outputs[int(value)]

        expected = tuple(outputs[item % 7] for item in items)
        for _ in range(2):
            seen.clear()
            same(candidate.run(prepare, finish, items), expected)
            assert seen == list(map(encode, range(7)))

    # Keep all three primitive types active when one partition fills the budget.
    def typed(i):
        v, t = divmod(i % 6300, 3)
        return v if t == 0 else str(v) if t == 1 else str(v).encode("ascii")

    compare(typed, lambda x: (tag(x), int(x)), items + items[::-1])
    compare(identity, lambda x: (tag(x), int(x)), (3, 3) + items + items[::-1])
    calls = []

    def record(x):
        calls.append(x)
        return x

    # Hits at capacity still work, then a new key evicts the large partition.
    keys = ("x", b"x") + tuple(range(4094)) + (0, 4094, "x", b"x", 0)
    same(candidate.run(keys.__getitem__, record, tuple(range(len(keys)))), keys)
    same(tuple(calls), keys[:4096] + (4094, 0))
    calls.clear()
    repeated = (0, 0) + tuple(range(1, 4096)) + (0, 4096, 0)
    same(candidate.run(record, identity, repeated), repeated)
    assert calls == list(range(4097)) + [0]


def check_errors():
    for fail_prepare in (True, False):
        for error in (KeyError(1), ValueError("bad"), StopIteration("stop")):
            trace = []

            def prepare(item):
                trace.append(("p", item))
                if fail_prepare and item == 2:
                    raise error
                return item // 2

            def finish(value):
                trace.append(("f", value))
                if not fail_prepare and value == 1:
                    raise error
                return None

            for inputs in ((0, 1, 2, 3), (2,)):
                trace.clear()
                try:
                    candidate.run(prepare, finish, inputs)
                except Exception as caught:
                    if type(error) is StopIteration:
                        assert type(caught) is RuntimeError and caught.__cause__ is error
                    else:
                        assert caught is error
                else:
                    raise AssertionError("lost callback error")
                expected = [("p", 0), ("f", 0), ("p", 1)] if len(inputs) > 1 else []
                expected.append(("p", 2))
                if not fail_prepare:
                    expected.append(("f", 1))
                assert trace == expected


def main():
    same(candidate.run(forbidden, forbidden, ()), ())
    same(candidate.run(abs, str, (-4,)), ("4",))
    papers = {b"mat": "Matte", b"sat": "Satin"}
    sheets = (b"SAT-31", b"mat-19", b"sat-42", b"SAT-31")
    labels = candidate.run(lambda x: x.partition(b"-")[0].lower(), papers.__getitem__, sheets)
    same(labels, ("Satin", "Matte", "Satin", "Satin"))
    check_types()
    check_reuse()
    check_errors()
    print("Passed stage, type, capacity, order and exception checks.")


if __name__ == "__main__":
    main()
