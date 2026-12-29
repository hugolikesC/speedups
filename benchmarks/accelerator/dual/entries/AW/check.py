"""Semantic tests for interleaving, type safety, cache boundaries and periods."""

from itertools import product
import sys

import candidate


def forbidden(*args):
    raise AssertionError("unexpected operation on an opaque value or its type")


class Meta(type):
    __eq__ = __ne__ = __hash__ = __repr__ = forbidden


class Opaque(metaclass=Meta):
    __slots__ = ()
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden
    __str__ = __repr__ = __int__ = __bytes__ = forbidden


class Number(int, metaclass=Meta):
    __eq__ = __ne__ = __hash__ = __bool__ = __int__ = forbidden


class Text(str, metaclass=Meta):
    __eq__ = __ne__ = __hash__ = __bool__ = __str__ = forbidden


class Buffer(bytes, metaclass=Meta):
    __eq__ = __ne__ = __hash__ = __bool__ = __bytes__ = forbidden


class Unhashable:
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = forbidden


def identity(x):
    return x


def classify(x):
    t = type(x)
    if t is bytes:
        return x[::-1]
    if t is str:
        return x.upper()
    if t is int:
        return (None, False, 0, x + 2)[x % 4]
    if t is bool:
        return b"bool"
    if t is float:
        return "float"
    return -1


def check(items, prepare=identity, finish=classify):
    expected = tuple(finish(prepare(x)) for x in items)
    actual = candidate.run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, wanted in zip(actual, expected):
        assert type(got) is type(wanted) and got == wanted


def periods():
    for seq in product((-1, -2), repeat=9):
        check(seq)
    for size in (7, 8, 63, 64, 65, 1023, 1024, 1025, 2047, 2048, 2049):
        check(tuple(i // 3 for i in range(size)))
        check(tuple(i % 13 for i in range(size)))
    for period in (1, 2, 3, 17, 123, 253, 511, 512):
        cycle = tuple("rack" + str(i) for i in range(period))
        items = tuple(cycle[i % period] for i in range(9 * 1024 + 3))
        seen = []

        def prepare(x):
            seen.append(x)
            return x

        assert candidate.run(prepare, classify, items) == tuple(map(classify, items))
        assert tuple(seen) == cycle
        check(items[:2045] + ("new",) + items[2046:])
    # Repeated keys at the beginning can make the first recurrence misleading.
    check((1, 1, 2, 2, 3, 2, 1) * 1819)
    check((1, 2, 1, 2, 3) * 511)
    check((b"one", b"two") * 512 + ("one", "two") * 512 + (1,) * 1025)


def transitions():
    unique = tuple(range(10987))
    repeated = (3, 5, 8, -1, -2) * 1875
    check(unique, identity, lambda x: -x)
    check(unique + repeated)
    check(repeated + unique)
    check(unique, lambda x: x if x < 4600 else x % 47)
    check(unique, lambda x: x // 16)
    check(unique, lambda x: (x, str(x), str(x).encode("ascii"))[x % 3])
    calls = []

    def finish(code):
        calls.append(code)
        return classify(code)

    assert candidate.run(lambda x: x % 29, finish, unique) == tuple(
        classify(x % 29) for x in unique)
    assert calls == list(range(29))
    # The same keys followed by a different finish must start fresh.
    assert candidate.run(lambda x: x % 29, identity, unique) == tuple(x % 29 for x in unique)


def type_safety():
    opaque = (Number(0), Text("x"), Buffer(b"x"), Opaque(), Unhashable(),
              (Unhashable(),), None, 1.0, True, False)
    bad = opaque * 200
    trace = []

    def first(x):
        trace.append(1)
        return x

    def second(x):
        trace.append(2)
        return x

    reply = candidate.run(first, second, bad)
    assert type(reply) is tuple and len(reply) == len(bad)
    assert all(type(x) is type(y) for x, y in zip(reply, bad))
    assert trace == [1, 2] * len(bad)
    varied = (0, 1, True, 1.0, False, "1", b"1", "x", b"x") + opaque
    check(varied * 149)
    check(tuple(range(4099)), lambda x: varied[x % len(varied)])
    for value in opaque:
        check((1,) * 1024 + (1,) * 611 + (value,) + (1,) * 412)
        check((b"a",) * 91 + (value,) + (b"a",) * 940)
    # Final results are opaque too, including on repetition and table expansion.
    for items in ((7, 9) * 630, (2, 2, 3, 2, 5) * 99, tuple(range(100))):
        answer = candidate.run(identity, lambda x: Opaque(), items)
        assert len(answer) == len(items) and all(type(x) is Opaque for x in answer)
    p = sys.hash_info.modulus
    assert hash(p) == hash(2 * p) and hash(-1) == hash(-2)
    collisions = (-1, -2, 0, p, 3 * p, p, 2 * p, 1 << 4900)
    check(collisions * 127, identity, lambda x: x + 1)
    check(tuple(range(500)), lambda x: collisions[x % len(collisions)], identity)


def errors():
    for seq in ((0, 1, 2), tuple(range(100)), (0, 1, 2) * 41, (0, 1, 0, 2, 1) * 41):
        for fail_first in (True, False):
            for problem in (KeyError(1), StopIteration("end"), ValueError("bad input")):
                trace = []

                def prepare(x):
                    trace.append(("prepare", x))
                    if fail_first and x == 1:
                        raise problem
                    return x

                def finish(x):
                    trace.append(("finish", x))
                    if not fail_first and x == 1:
                        raise problem
                    return None

                try:
                    candidate.run(prepare, finish, seq)
                except Exception as error:
                    if type(problem) is StopIteration:
                        assert type(error) is RuntimeError
                    else:
                        assert error is problem
                else:
                    raise AssertionError("lost callback error")
                want = [("prepare", 0), ("finish", 0), ("prepare", 1)]
                if not fail_first:
                    want.append(("finish", 1))
                assert trace == want

    # A nearly matching continuation cannot hide an error in its final item.
    missing = KeyError("last item")

    def reject(x):
        if x == 7:
            raise missing
        return x

    for stages in ((identity, reject), (reject, identity)):
        try:
            candidate.run(*stages, (2, 3) * 1535 + (2, 7))
        except KeyError as exc:
            assert exc is missing
        else:
            raise AssertionError("replayed a changed final position")


def main():
    # Shelf boards are ordered in 10 cm increments from measurements in mm.
    widths = (101, 184, 200, 301, 100, 101, 399, 401)
    result = candidate.run(lambda mm: (mm + 99) // 100,
                           lambda units: f"{units * 10} cm", widths)
    assert result == ("20 cm", "20 cm", "20 cm", "40 cm",
                      "10 cm", "20 cm", "40 cm", "50 cm")
    check(())
    check((1,))
    periods()
    transitions()
    type_safety()
    errors()
    print("Passed ordered map, periods, late transitions, mixed values and callback errors")


if __name__ == "__main__":
    main()
