"""Small deterministic stress checks for Reuse."""

from collections import Counter
from itertools import product

from experiment import Reuse


def bounded(engine):
    assert len(engine.paths) <= 2
    assert sum(len(table) for _, table in engine.paths.values()) == engine.size <= 64
    for path, (_, table) in engine.paths.items():
        assert len(path) <= 8 and len(table) <= 64
    assert 0 <= engine.skip <= 96 and 0 <= engine.failures < 32


def branching(row):
    k = row[0]
    if k == 0:
        return None
    if k == 1:
        return row[-1], row[-1]
    return row[row[1] + 1], row[2], k


def main():
    rows = tuple(product(range(3), range(3), (-1, 0, 1), (-10**9, 10**9)))
    for fn in (branching, lambda r: None, lambda r: r[-1],
               lambda r: (r[2],) * (r[0] + 1)):
        forward, reverse = Reuse(fn), Reuse(fn)
        saved = []
        for row in rows * 5:
            for obj, record in ((forward, row), (reverse, (row[0], row[1], -row[2], -row[3]))):
                expected = fn(record)
                result = obj(record)
                assert result == expected and type(result) is type(expected)
                saved.append((result, expected))
                bounded(obj)
        del obj, forward, reverse
        assert all(result == expected for result, expected in saved)

    for reads in (8, 9, 100):
        log = Counter()
        reuse = Reuse(lambda row: sum(row[1] for _ in range(reads)), log)
        for i in range(128):
            assert reuse((i, -1)) == -reads
        assert log["stores"] == (reads == 8)
        assert log["wide"] == (0 if reads == 8 else 32)
        assert log["forwarded"] == reads * (1 if reads == 8 else 32)
        bounded(reuse)

    # The pause deliberately gives up hits, then ends even without a miss.
    log = Counter()
    reuse = Reuse(lambda row: row[0], log)
    for i in range(32):
        assert reuse((i,)) == i
    for _ in range(97):
        assert reuse((0,)) == 0
    assert log["bypass"] == 96 and log["stores"] == 32 and reuse.failures == 0

    # Isolated hits can defeat the pause. Eviction still bounds storage.
    log = Counter()
    reuse = Reuse(lambda row: row[0], log)
    for i in range(512):
        assert reuse((i,)) == i
        if i % 16 == 15:
            assert reuse((i,)) == i
        bounded(reuse)
    assert log["bypass"] == 0 and log["evicted"] == 448

    # Fill one path, rebalance across two and evict a complete path.
    log = Counter()
    reuse = Reuse(lambda r: r[1 + r[0]], log)
    for channel, count in enumerate((64, 32, 1)):
        for i in range(count):
            row = (channel, i, i + 1, i + 2)
            for _ in range(2):
                assert reuse(row) == channel + i
                bounded(reuse)
        assert reuse.size == (64, 64, 33)[channel]
    assert log["evicted"] == 64 and log["drops"] == 1
    print("Reuse checks passed")


if __name__ == "__main__":
    main()
