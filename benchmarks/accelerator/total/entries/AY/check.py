"""Direct comparisons with per-key limits on both callback counts."""

from collections import Counter
from itertools import product

from candidate import run


class FrozenAnswer(tuple):
    __slots__ = ()
    __hash__ = None


def check(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    raw_calls, final_calls = Counter(), Counter()

    def start(item):
        raw_calls[item] += 1
        return prepare(item)

    def end(value):
        final_calls[value] += 1
        return finish(value)

    got = run(start, end, items)
    assert type(got) is tuple and len(got) == len(items)
    assert all(type(a) is type(b) and a == b for a, b in zip(got, expected))
    assert raw_calls <= Counter(items)
    assert final_calls <= Counter(middle)
    return raw_calls, final_calls


def identity(x):
    return x


def binary(x):
    return str(x).encode("ascii")


def main():
    assert run(identity, identity, ()) == ()
    assert run(int, lambda n: n + 8, (b"5",)) == (13,)
    rows = (b"red/1", b"red/2", b"blue/3", b"red/1") * 16
    assert run(lambda x: x.partition(b"/")[0].decode("ascii"), len, rows) == (3, 3, 4, 3) * 16

    for n in (0, 1, 7, 8, 9, 63, 64, 65, 255, 256, 257, 1025):
        check(tuple(range(n)), binary, len)
        check(tuple(range(n)), lambda x: x % 3, str)
        check((b"one",) * n, len, lambda x: ())
    for bits in product((0, 1), repeat=8):
        check(bits, str, lambda x: FrozenAnswer((x, None)))

    # Distinct records can still share the final calculation.
    a, b = check(tuple(range(1024)), lambda x: str(x % 16), binary)
    assert len(a) == 1024 and sum(b.values()) == 16

    rising = tuple(range(128)) + (700, 701, 702, 700) * 64
    for stream in (rising, rising[::-1]):
        a, b = check(stream, identity, binary)
        assert a[700] == b[700] == 1
        a, b = check(tuple(range(len(stream))), stream.__getitem__, str)
        assert len(a) == len(stream) and b[700] == 1

    for make_raw in (identity, str, binary):
        for make_value in (identity, str, binary):
            data = tuple(map(make_raw, rising[::2] + rising[1::2]))
            check(data, lambda x: make_value(int(x) % 7), lambda y: (y, None))
            check(data[::-1], lambda x: make_value(int(x) % 4), lambda y: int(y) ** 2)

    answers = (None, False, (), 0, b"", "", (1, None))
    keys = (-1, -2, 0, 1, 2, 1 << 200, -(1 << 210)) * 64
    assert hash(-1) == hash(-2)
    check(keys, identity, lambda x: answers[x % len(answers)])
    check(tuple(range(512)) + (0, 511), identity, lambda x: -x)
    check((100,) + (1, 2) * 300 + (200,), binary, int)
    check((100,) + (1, 2) * 31 + (200,), identity, binary)
    check(tuple(range(120)) + (999,) * 200, identity, lambda x: False)
    check(tuple("x" * 160 + str(i) for i in range(512)), identity, len)

    limit = 131072
    assert run(len, lambda x: None, (b"full",) * limit) == (None,) * limit


if __name__ == "__main__":
    main()
