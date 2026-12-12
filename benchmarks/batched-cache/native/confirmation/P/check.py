"""Independent checks using a literal recency list and the standard library LRU."""
from functools import lru_cache
from itertools import product

if __package__:
    from .audit import counts
else:
    from audit import counts


def reference(batches, k):
    stream = [key for batch in batches for key in batch]

    def misses(capacity):
        @lru_cache(maxsize=min(capacity, len(stream)))
        def lookup(key):
            return None

        for key in stream:
            lookup(key)
        return lookup.cache_info().misses

    order = []
    calls, peak = 0, 1
    for batch in batches:
        for key in batch:
            if key in order:
                order.remove(key)
            else:
                calls += 1
            order.append(key)
        peak = max(peak, len(order))
        order = order[-k:]
    return dict(direct=len(stream), lru=misses(k), larger=misses(peak),
                unlimited=len(set(stream)), chain=calls, peak=peak), order


def verify(batches, k):
    expected, order = reference(batches, k)
    actual = counts(iter(batches), k)
    assert type(actual) is dict and actual == expected, (k, batches, actual, expected)
    assert all(type(v) is int and v >= 0 for v in actual.values())
    distinct = actual["unlimited"]
    assert max(1, min(k, distinct)) <= actual["peak"] <= max(1, distinct)
    assert distinct <= actual["larger"] <= actual["chain"] <= actual["lru"] <= actual["direct"]
    return actual, order


def all_splits():
    for length in range(1, 6):
        for word in product("abc", repeat=length):
            for cuts in range(1 << (length - 1)):
                batches = [[word[0]]]
                for i, key in enumerate(word[1:]):
                    if cuts & (1 << i):
                        batches.append([])
                    batches[-1].append(key)
                yield batches


def boundaries(k):
    pool = ["meter/" + str(i) for i in range(2 * k + 1)]
    panel, spill = pool[:k], pool[k:]
    prefix = []
    for batch in (panel[:(k + 1) // 2], panel[::-1], panel[:2] * 3, [],
                  spill + panel + spill[::2] + spill[:1]):
        prefix.append(batch)
        base, order = verify(prefix, k)
        # Probe immediately before and after each key's eviction.
        for rank, key in enumerate(order):
            for miss in (0, 1):
                n = k - len(order) + rank + miss
                fresh = ["new/" + str(i) for i in range(n)]
                probe = counts(prefix + [fresh, [("!" + key)[1:]]], k)
                for label in ("chain", "lru"):
                    assert probe[label] == base[label] + n + miss, (label, k, rank, n)


def check():
    if not __debug__:
        raise RuntimeError("Run without -O")
    for batches in ([], [[], []], [[], ["x", "x"], [], ["x", "y"]]):
        verify(batches, 64)
    strict = [["a", "b", "a"], ["b"], ["c"], ["a"], ["a"]]
    assert verify(strict, 1)[0] == dict(direct=7, lru=6, larger=4, unlimited=3, chain=5, peak=2)

    for batches in all_splits():
        for k in (1, 2, 3, 4):
            verify(batches, k)
    for k in (1, 2, 3, 16, 64):
        boundaries(k)

    long_stream = ["channel/" + str(i % 137) for i in range(1600)]
    for k in (16, 64):
        rows = [long_stream[:520], [], long_stream[520:900], long_stream[900:]]
        assert verify(rows, k)[0]["peak"] == 137

    # Equal strings may have distinct identities. Similar-looking keys can differ.
    a = "station/17"
    b = ("!" + a)[1:]
    assert a is not b and a == b
    rows = [[a, b, "", "\x00"], ["é", "e\u0301", b], [], [a, "é", "x\x00y"]]

    def borrowed():
        buffer = []
        for row in rows:
            buffer[:] = row
            yield buffer
            assert buffer == row
        buffer.clear()

    for k in (1, 2, 16, 64, 10**30):
        expected, _ = verify(rows, k)
        assert expected["unlimited"] == 6
        assert counts(borrowed(), k) == expected
    for batches, k, error in (([], 0, ValueError), ([], True, TypeError),
                              ([["ok", 1]], 3, TypeError), ([("x",)], 2, TypeError)):
        try:
            counts(batches, k)
        except error:
            continue
        raise AssertionError("accepted invalid input")
    print("Counts, inequalities, boundary orders and one-pass inputs passed.")


if __name__ == "__main__":
    check()
