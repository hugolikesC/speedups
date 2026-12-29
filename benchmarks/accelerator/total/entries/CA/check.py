"""Check values, ordering, exact types and the callback budget at each stage."""

from collections import Counter
from sys import hash_info

from candidate import run


def identity(x):
    return x


def verify(prepare, finish, items):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    raw_budget, middle_budget = Counter(items), Counter(middle)

    def first(x):
        assert type(x) is type(items[0]) and raw_budget[x] > 0
        raw_budget[x] -= 1
        return prepare(x)

    def second(y):
        assert type(y) is type(middle[0]) and middle_budget[y] > 0
        middle_budget[y] -= 1
        return finish(y)

    actual = run(first, second, items)
    assert type(actual) is tuple and actual == expected
    assert all(type(a) is type(b) for a, b in zip(actual, expected))
    return sum(raw_budget.values()), sum(middle_budget.values())


class Frozen(tuple):
    __slots__ = ()
    __hash__ = None


def main():
    assert run(identity, str, ()) == ()
    assert run(abs, str, (-11,)) == ("11",)
    # Production lot labels discard the individual piece number.
    lots = (b"oak/45", b"ash/12", b"oak/90", b"oak/45")
    assert run(lambda s: s.partition(b"/")[0], bytes.upper, lots) == (
        b"OAK", b"ASH", b"OAK", b"OAK")
    false_values = (None, False, (), 0, b"", "", Frozen())
    for n in (0, 1, 2, 31, 32, 33, 257, 2047, 2048, 2049, 4097):
        verify(identity, lambda i: false_values[i % 7], tuple(range(n)))
        verify(str, lambda s: false_values[int(s)], tuple(i % 7 for i in range(n)))

    block = tuple(range(2048))
    shift = block[1:] + block[:1]
    # Each block has no internal repeats. Their overlapping samples let the
    # second block use results already computed for the first.
    saved = verify(str, str.upper, block + shift)
    assert saved == (2048, 2048)
    saved = verify(lambda x: (x + x // 2048) % 2048, str, tuple(range(4096)))
    assert saved == (0, 2048)

    encoders = (identity, str, lambda x: str(x).encode("ascii"))
    for raw_type in encoders:
        raw = tuple(raw_type(i // 3) for i in range(4133))
        for middle_type in encoders:
            verify(lambda x: middle_type(int(x) % 7), lambda x: false_values[int(x)], raw)

    # All keys present except one in the middle of an otherwise familiar block.
    hot = tuple(str(i // 64) for i in block)
    edited = hot[:700] + ("200",) + hot[701:]
    traffic = hot + hot + edited + tuple(map(str, range(1000, 3048))) + hot[::-1]
    verify(str.encode, bytes.upper, traffic)
    saved = verify(lambda x: str(x // 24).encode(), bytes.decode, tuple(range(9000)))
    assert saved[0] == 0 and saved[1] > 0
    verify(bytes.decode, str.upper, tuple(x.encode() for x in traffic[::-1]))

    # A tiny cluster at the start can mislead the sampler.
    verify(identity, str, (3, 3, 3) + block[3:])
    colliding = tuple(i * hash_info.modulus + 8 for i in range(-7, 8)) * 50
    verify(identity, lambda x: Frozen((x,)), colliding)
    verify(lambda x: x % 2, lambda x: (None, False)[x], block + block)
    assert run(identity, lambda x: (), (2,) * 131072) == ((),) * 131072
    assert run(identity, lambda x: 1, hot) == (1,) * len(hot)
    assert run(identity, lambda x: 2, hot) == (2,) * len(hot)
    print("Passed both stages, block boundaries and call bounds.")


if __name__ == "__main__":
    main()
