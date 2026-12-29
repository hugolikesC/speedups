"""Compare complete replies and bound each callback's argument counts."""

from collections import Counter

from candidate import run


def same(a, b):
    assert type(a) is type(b)
    if type(b) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            same(x, y)
    else:
        assert a == b


def check(prepare, finish, items, expected=None):
    raw, mid = Counter(), Counter()

    def first(x):
        raw[x] += 1
        return prepare(x)

    def last(x):
        mid[x] += 1
        return finish(x)

    prepared = tuple(map(prepare, items))
    direct = tuple(map(finish, prepared))
    if expected is not None:
        same(direct, expected)
    same(run(first, last, items), direct)
    assert raw <= Counter(items)
    assert mid <= Counter(prepared)
    return sum(raw.values()), sum(mid.values())


def main():
    assert check(str, len, (), ()) == (0, 0)
    assert check(bytes.lower, len, (b"FILE",), (4,)) == (1, 1)
    palette = (None, False, (), "blue")
    calls = check(lambda x: x // 10, palette.__getitem__, (11, 10, 20, 11, 37, 7, 23, 37),
                  (False, False, (), False, "blue", None, (), "blue"))
    assert calls == (6, 4)
    assert check(str, len, (17,) * 257) == (1, 1)
    assert check(str, str.upper, tuple(range(2000))) == (2000, 2000)
    assert check(lambda i: i % 9, str, tuple(range(809))) == (809, 9)
    assert check(str, len, tuple(range(2048)) * 2) == (2048, 2048)
    mirrored = tuple(range(256)) + tuple(range(255, -1, -1))
    assert check(lambda i: i % 5, str, mirrored) == (256, 5)

    # Incomplete cycles, multiple representations of the same class and
    # one edit far from the apparent repeated prefix.
    for n in (2, 31, 32, 33, 127, 513):
        codes = tuple(i % 47 for i in range(n))
        check(lambda x: x // 5, str, codes)
        check(lambda x: x % 7, str, codes[::2] + codes[1::2])
    base = tuple(i % 8 for i in range(330))
    check(str, len, base[:111] + (21,) + base[112:])
    mixed = tuple("rack-%d" % (i % 23) for i in range(750))
    cold = tuple("shelf-%d" % i for i in range(1000))
    check(str.encode, bytes.upper, cold + mixed + cold[::-1] + mixed[:40])
    check(bytes.lower, bytes.upper, (b"A", b"a", b"B", b"c", b"b") * 210)
    check(int, lambda x: (x, False, (), None), (-1, -2, 0, (1 << 61) - 1) * 93)

    # A strong negative case. Every sampled key is distinct at both stages.
    hidden = tuple(i if i % 17 < 2 else -1 for i in range(576))
    assert check(int, str, hidden) == (576, 576)
    assert run(abs, lambda x: None, (-7,) * 131072) == (None,) * 131072
    print("PASS")


if __name__ == "__main__":
    main()
