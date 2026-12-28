"""Differential and accounting checks for ChunkMemo."""

from collections import Counter
from itertools import product

from experiment import ChunkMemo, earnings, image, smooth


def near(n, i):
    return b'x' * (n - 2) + bytes((i, 0))


def test_calls():
    # Same object, fresh equal object, near miss, unrelated and bypass cases.
    pool = (near(64, 0), near(64, 0), near(64, 1), image(6), b'', bytes(1024))
    assert pool[0] is not pool[1]
    old = []
    a = ChunkMemo(smooth)
    b = ChunkMemo(earnings)
    for seq in product(pool, repeat=3):
        for x in seq:
            assert b(x) == earnings(x)
            old.append((a(x), smooth(x)))
    del a, b
    assert all(result == wanted for result, wanted in old)
    stats = Counter()
    cache = ChunkMemo(lambda x: None, stats)
    for n in (0, 63, 1024, 8192):
        assert cache(bytes(n)) is None
    assert not stats
    for x in (pool[0], pool[1], pool[1]):
        assert cache(x) is None
    assert stats["hits"] == 2


def test_switch():
    # Start the run at different positions in the skip cycle and with old debt.
    for lo in (64, 128, 256, 512):
        for prefix in range(2, 20):
            stats = Counter()
            memo = ChunkMemo(earnings, stats)
            for j in range(prefix):
                x = near(2 * lo - 1, j)
                assert memo(x) == earnings(x)
            assert stats["hits"] == 0
            assert stats["probes"] <= min(prefix, 3) + max(0, prefix - 3) // 8
            for j in range(1, 33):
                before = stats["hits"]
                x = near(lo, 0)
                assert memo(x) == earnings(x)
                if before or j >= 23:
                    assert stats["hits"] == before + 1

    # Promotion must remove the old protected rival with the same tag.
    stats = Counter()
    memo = ChunkMemo(earnings, stats)
    for j in (0, 0, *([1] * 32)):
        x = near(75, j)
        assert memo(x) == earnings(x)
    assert stats["drops"] == 1 and stats["failed"] == 1


def test_intervals():
    stats = Counter()
    memo = ChunkMemo(lambda x: x[-2], stats)
    trace = []
    for n in (127, 255, 511, 1023, 64, 128, 256, 512):
        for i in range(24):
            before = stats["failed_bytes"]
            assert memo(near(n, i)) == i
            trace.append((n, stats["failed_bytes"] - before))
    assert stats["failed"] and stats["blocked"]
    for start in range(len(trace)):
        size = failed = 0
        maxima = {}
        for n, charge in trace[start:]:
            size += n
            failed += charge
            if charge:
                b = n.bit_length()
                maxima[b] = max(maxima.get(b, 0), n)
            assert 8 * (failed - sum(maxima.values())) <= size


if __name__ == "__main__":
    test_calls()
    test_switch()
    test_intervals()
    print("ok")
