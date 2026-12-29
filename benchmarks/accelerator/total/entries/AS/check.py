"""Ordered answers and per-key call budgets for both stages."""

from collections import Counter
from sys import hash_info

from candidate import run


def check(items, prepare, finish):
    values = tuple(map(prepare, items))
    expected = tuple(map(finish, values))
    sources, middles = Counter(), Counter()

    def first(x):
        sources[x] += 1
        return prepare(x)

    def second(x):
        middles[x] += 1
        return finish(x)

    got = run(first, second, items)
    assert type(got) is tuple and len(got) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(got, expected))
    assert sources.keys() == set(items) and sources <= Counter(items)
    assert middles.keys() == set(values) and middles <= Counter(values)
    return sources.total(), middles.total()


def main():
    assert run(str, len, ()) == ()
    assert run(str, len, (908,)) == (3,)
    assert run(abs, str, (-2, 1, 2)) == ("2", "1", "2")
    for n in (0, 1, 63, 64, 65, 257, 1025):
        check(tuple(range(n)), str, lambda s: (s, s * 100))

    answers = (None, False, (), 0, b"", "", True, 1)
    unique = tuple(range(4096))
    assert check(unique, lambda i: i % 8, answers.__getitem__) == (4096, 8)
    assert check(unique, lambda i: b"same", len) == (4096, 1)
    assert check((b"x",) * 512, len, str) == (1, 1)

    # Repeated records, with more unique records than the sample can hold.
    raw = ("spare",) * 100 + tuple("s%d" % i for i in range(400)) + ("spare",) * 8
    assert check(raw, str.encode, bytes.upper) == (401, 401)
    assert check(raw, len, answers.__getitem__)[0] == 401
    check(raw[::-1], len, answers.__getitem__)

    # Initial diversity hides a long run. Initial repetition can also mislead.
    check(unique, lambda x: x if x < 64 else -1, abs)
    check(unique, lambda x: 0 if x < 64 else x, str)
    check(unique, lambda x: 1 if x == 4095 else 0, answers.__getitem__)
    check(unique, lambda x: b"x" if x < 2000 or x % 2 else b"y", bytes.upper)
    check((7, 7) + unique[2:-2] + (7, 7), str, len)
    check((7,) * 250 + (9,) + (7,) * 250, str, int)

    step = hash_info.modulus
    colliding = tuple(i * step for i in range(-6, 7)) + (-1, -2)
    check(colliding * 150, abs, str)
    check(unique, lambda x: colliding[x % len(colliding)], str)
    check(tuple(b"tag%04d" % i for i in range(400)), lambda b: b[-1:], bytes.decode)

    # Maximum batch size and an opaque, unhashable, immutable result.
    class Token:
        __slots__ = ()
        __hash__ = None

        def __bool__(self):
            raise AssertionError("answer truth was inspected")

    batch = ("a", "b", "b", "c") * 32768
    result = run(str.upper, lambda value: Token(), batch)
    assert type(result) is tuple and len(result) == len(batch)
    assert all(type(v) is Token for v in result)
    print("Distinct, grouped, mixed-frequency and boundary checks passed.")


if __name__ == "__main__":
    main()
