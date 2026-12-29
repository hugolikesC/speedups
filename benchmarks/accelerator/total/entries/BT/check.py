"""Check both expansion steps against full per-position evaluation."""

from collections import Counter

from candidate import run


class Frozen(tuple):
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise AssertionError("answer used as a flag")


def verify(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    raw_calls, finish_calls = [], []

    def first(x):
        raw_calls.append(x)
        return prepare(x)

    def second(x):
        finish_calls.append(x)
        return finish(x)

    actual = run(first, second, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))
    assert Counter(raw_calls) <= Counter(items)
    assert Counter(finish_calls) <= Counter(middle)
    return len(raw_calls), len(finish_calls)


def periods():
    # Every possible shift, including short tails near a change in sample spacing.
    for n in (8, 9, 15, 16, 17, 31, 63, 64, 65, 127, 128, 129):
        ids = tuple(range(n))
        for p in range(1, n):
            seq = tuple(i % p for i in range(n))
            assert verify(seq, abs, str) == (p, p)
            assert verify(ids, seq.__getitem__, str) == (n, p)

    # Both layers have different partial periods. The finished objects are large.
    rows = tuple(i % 257 for i in range(4317))
    assert verify(rows, lambda i: str(i % 11), lambda x: (x,) * 256) == (257, 11)
    unique = tuple(range(9053))
    assert verify(unique, lambda i: str(i % 997), str.encode) == (9053, 997)

    # The endpoint checks pass, but an interior change rules out period 17.
    broken = tuple(i % 17 if i != 205 else -99 for i in range(1024))
    verify(broken, lambda x: x, lambda x: (x, -x))
    verify(tuple(range(1024)), broken.__getitem__, str)

    # Repetitions within the block must be expanded before tiling the block.
    block = (19, -2, -2, -1, -2, 0, 3, 3, 3)
    verify(block * 80 + block[:7], lambda x: str(x % 3), str.encode)


def cases():
    assert verify((), str, str.upper) == (0, 0)
    assert run(int, abs, (b"-81",)) == (81,)
    assert run(abs, str, (-2, 9, -2)) == ("2", "9", "2")
    verify(tuple(range(1501)), str, str.encode)
    assert verify((b"blue",) * 5001, bytes.upper, len) == (1, 1)
    assert verify((0, 0) + tuple(range(1, 512)), abs, abs) == (512, 512)

    irregular = (3,) * 81 + tuple(range(372)) + (-1, -2, 1 << 170, -1) * 9
    verify(irregular, lambda x: x // 9, lambda x: Frozen((x,)))
    casts = (int, str, lambda x: str(x).encode("ascii"))
    answers = (None, False, 0, (), b"", "", frozenset())
    for raw in casts:
        for prepared in casts:
            verify(tuple(map(raw, irregular)), lambda x: prepared(int(x) % 7),
                   lambda x: answers[int(x)])

    # Exercise the largest gather with a nonconstant sequence starting in a run.
    keys = (0, 0, 1, 2) * 32768
    assert verify(keys, abs, answers.__getitem__) == (3, 3)
    assert run(abs, answers.__getitem__, keys) == (None, None, False, 0) * 32768


if __name__ == "__main__":
    cases()
    periods()
    print("Expansion checks passed")
