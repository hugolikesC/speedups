"""Check ordered calls, exact primitive dispatch and safe fallback."""

import sys

import candidate


def identity(value):
    return value


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    actual = candidate.run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for answer, target in zip(actual, expected):
        assert type(answer) is type(target)
        assert answer == target


def fail(*args):
    raise AssertionError("opaque value inspected")


class GuardedType(type):
    __hash__ = __eq__ = __ne__ = fail


class Ticket(int, metaclass=GuardedType):
    __hash__ = __eq__ = __ne__ = __lt__ = __str__ = __repr__ = fail
    __bool__ = __index__ = __int__ = fail


class Name(str, metaclass=GuardedType):
    __hash__ = __eq__ = __ne__ = __str__ = __repr__ = __bool__ = fail


class Label(bytes, metaclass=GuardedType):
    __hash__ = __eq__ = __ne__ = __bytes__ = __repr__ = __bool__ = fail


class Token(metaclass=GuardedType):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __repr__ = __str__ = __bool__ = fail


def distinguish(value):
    types = (int, bool, float, str, bytes, Ticket, Name, Label, Token, tuple, type(None))
    for i, kind in enumerate(types):
        if type(value) is kind:
            return (0, False, 0.0, "0", b"0", 5, 6, 7, 8, 9, None)[i]
    raise AssertionError("unexpected argument type")


def mixed():
    values = (1, True, 1.0, "1", b"1", Ticket(1), Name("1"), Label(b"1"),
              Token(), (Token(),), None)
    compare(identity, distinguish, values * 100)
    compare(lambda i: values[i % len(values)], distinguish, tuple(range(2200)))
    compare(identity, float.hex, (0.0, -0.0) * 128)
    compare(lambda i: (0.0, -0.0)[i % 2], float.hex, tuple(range(1000)))
    compare(lambda i: i % 4, lambda key: (None, False, 0.0, 0)[key], tuple(range(800)))
    # The first repeated intermediate is outside the source sample. Never
    # compare its two original keys unless their exact types allow it.
    for left, right in ((Token(), Token()), (b"a", "a"), (True, 0)):
        row = (left,) + tuple(range(1, 16)) + (right,)
        compare(lambda x: x if type(x) is int else 0, identity, row)
    result = candidate.run(identity, lambda x: Token(), (1, "1", b"1") * 30)
    assert type(result) is tuple and len(result) == 90
    assert all(type(x) is Token for x in result)

    events = []

    def passthrough(x):
        events.append(1)
        return x

    tagged = (Ticket(0), Name(""), Label(b""), Token(), True, 1.0) * 101
    result = candidate.run(passthrough, passthrough, tagged)
    assert len(events) == 2 * len(tagged)
    assert all(type(x) is type(y) for x, y in zip(result, tagged))


def alternate(index):
    number, kind = divmod(index, 3)
    if not kind:
        return number
    text = str(number)
    return text if kind == 1 else text.encode("ascii")


def changes():
    distinct = tuple(range(12000))
    compare(identity, lambda x: -x, distinct)
    compare(identity, identity, tuple(alternate(i // 2) for i in distinct))
    compare(lambda x: alternate(x // 2), identity, distinct)
    compare(identity, identity, tuple(i % 61 for i in distinct))
    compare(lambda x: x % 257, lambda x: x * x, distinct)
    prime = sys.hash_info.modulus
    collisions = (-2, -1, 0, prime, -prime, 2 * prime, 2**250) * 150
    compare(identity, lambda x: x + 1, collisions)
    compare(lambda i: collisions[i % len(collisions)], identity, distinct)

    # The first part has no shared keys. Reuse should still start later.
    called = []

    def format_bin(code):
        called.append(code)
        return f"Bin {code:02d}"

    def bin_number(i):
        return i if i < 900 else -1 - i % 9

    actual = candidate.run(bin_number, format_bin, distinct)
    assert actual == tuple(f"Bin {bin_number(i):02d}" for i in distinct)
    assert len(called) < len(distinct)
    compare(bin_number, lambda x: str(x), distinct)


def errors():
    for size, bad in ((4, 2), (70, 0), (70, 42), (600, 148), (600, 310), (600, 419)):
        items = tuple(range(size))
        for stage in (0, 1):
            for problem in (KeyError("ticket"), ValueError("slot"), StopIteration("end")):
                events = []

                def prepare(x):
                    events.append((x, 0))
                    if x == bad and not stage:
                        raise problem
                    return x

                def finish(x):
                    events.append((x, 1))
                    if x == bad and stage:
                        raise problem
                    return -x

                try:
                    candidate.run(prepare, finish, items)
                except RuntimeError:
                    assert type(problem) is StopIteration
                except (KeyError, ValueError) as caught:
                    assert caught is problem
                else:
                    raise AssertionError("callback error was lost")
                expected = [(i, s) for i in range(bad + 1) for s in (0, 1)]
                assert events == expected[:2 * bad + 1 + stage]


def main():
    # Seat numbers share section labels, even across different rows.
    seats = (203, 115, 222, 203)
    answer = candidate.run(lambda seat: seat // 100, lambda s: f"Section {s}", seats)
    assert answer == ("Section 2", "Section 1", "Section 2", "Section 2")
    compare(identity, identity, ())
    compare(identity, identity, (None,))
    mixed()
    changes()
    errors()


if __name__ == "__main__":
    main()
