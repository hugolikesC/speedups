"""Small exhaustive and mixed-trace tests for the incremental method."""

from random import Random

from experiment import Meter, Windows, newlines


def signed(data, a, b):
    return sum(data[a:b])


def endpoints():
    huge = 1 << 120
    row = (huge, -1, 7, -huge, 8, -27)
    spans = [(a, b) for a in range(7) for b in range(a, 7)]
    for a, b in spans:
        for c, d in spans:
            memo = Windows((row,), signed, 1, 1)
            first = memo.query(0, a, b)
            assert memo.query(0, c, d) == sum(row[c:d])
            assert first == sum(row[a:b])


def mixed(seed):
    rand = Random(seed).random
    docs = tuple(bytes(int(15 * rand()) for _ in range(128)) for _ in range(7))
    caches = [Windows(docs, newlines, n, floor, extra, keep)
              for n, floor, extra, keep in ((1, 1, 0, True), (3, 5, 2, True),
                                            (3, 7, 6, False), (7, 129, 0, True))]
    for _ in range(1500):
        k = int(7 * rand())
        a, b = sorted((int(129 * rand()), int(129 * rand())))
        expected = sum(v == 10 for v in docs[k][a:b])
        for cache in caches:
            assert cache.query(k, a, b) == expected


def admission():
    docs = (b"\n" * 16, b"." * 16, b"........\n.......")
    count = Meter(newlines)
    cache = Windows(docs, count, 1, 4, 1)
    keys = (0, 1, 0, 2, 1, 1, 1)
    assert [cache.query(i, 0, 16) for i in keys] == [16, 0, 16, 1, 0, 0, 0]
    assert (count.calls, count.items) == (5, 80)
    assert cache.query(0, 0, 3) == 3
    assert cache.query(1, 0, 16) == 0
    assert (count.calls, count.items) == (6, 83)


if __name__ == "__main__":
    endpoints()
    mixed(1)
    mixed(2)
    admission()
    print("Passed endpoint pairs, mixed traces and admission checks")
