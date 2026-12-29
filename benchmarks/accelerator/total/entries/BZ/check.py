"""Small exact comparisons, including callback argument budgets."""

from collections import Counter

from candidate import run


def compare(items, prepare, finish):
    values = tuple(map(prepare, items))
    expected = tuple(map(finish, values))
    first, second = Counter(), Counter()

    def observed_prepare(x):
        first[x] += 1
        return prepare(x)

    def observed_finish(y):
        second[y] += 1
        return finish(y)

    actual = run(observed_prepare, observed_finish, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want
    assert first <= Counter(items) and second <= Counter(values)
    return sum(first.values()), sum(second.values())


def identity(x):
    return x


def answer(y):
    return (None, False, (), 0, b"", "", (1, False))[int(y) % 7]


def main():
    assert run(len, abs, ()) == ()
    assert run(len, str, (b"box",)) == ("3",)
    assert run(abs, answer, (1, -2, 0, -1)) == (False, (), None, False)
    for n in (0, 1, 2, 31, 32, 63, 64, 255, 256, 257, 2047, 2048, 2049, 4097):
        compare(tuple(range(n)), identity, answer)
        compare(tuple(i % 7 - 4 for i in range(n)), abs, answer)

    ids = tuple(range(8193))
    for encode in (identity, str, lambda i: str(i).encode("ascii")):
        for project in (identity, str, lambda i: str(i).encode("ascii")):
            first, second = compare(tuple(map(encode, ids)),
                                    lambda x: project(int(x) % 7), answer)
            assert first == len(ids) and second < first

    cold = tuple(range(10000, 11800))
    for period in (5, 24):
        hot = tuple(i % period for i in range(248))
        for wave in (cold + hot, hot + cold):
            first, second = compare(wave, identity, answer)
            assert first < len(wave)
            first, second = compare(tuple(range(len(wave))), wave.__getitem__, answer)
            assert second < first

    # Repeated blocks with fresh keys hidden behind known endpoints.
    block = tuple(range(2048))
    changed = block[:8] + tuple(range(8000, 10032)) + block[-8:]
    single = block[:-2] + (-17, block[-1])
    sequence = block * 3 + single + changed + block + changed[::-1]
    compare(sequence, identity, answer)
    compare(tuple(range(len(sequence))), sequence.__getitem__, answer)

    collision = tuple(i * (2**61 - 1) for i in range(-7, 8))
    compare(collision * 30, identity, lambda x: x - 1)
    compare(("", "a", "b") * 100, str.encode, lambda b: (b, len(b)))
    compare((b"", b"0", b"1") * 100, bytes.decode, lambda x: (x, False))
    compare(tuple("a" if i < 2048 else "b" for i in range(4097)), len, answer)
    compare((b"sku",) * 131072, len, answer)
    # A regular sequence counter can hide a repeated value from every sample.
    first, second = compare(tuple(range(512)),
                            lambda i: i if i < 12 or i >= 500 or i % 16 == 12 else -1,
                            answer)
    assert first == second == 512
    compare((0,) * 80, identity, lambda y: None)
    compare((0,) * 80, identity, lambda y: "changed")
    print("All checks passed")


if __name__ == "__main__":
    main()
