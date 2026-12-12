"""Single-threaded, deterministic binary ranking comparison."""
from heapq import nlargest
from operator import mul
from random import Random
from statistics import median
from time import perf_counter_ns as clock

if __package__:
    from .index import BinaryIndex
else:
    from index import BinaryIndex


def trial(n, d, uniform=False):
    rng = Random(723)
    def mask():
        if not uniform:
            return rng.getrandbits(d)
        x = rng.getrandbits(d//2)
        return x | (((1 << (d//2))-1-x) << (d//2))

    def unpack(x):
        return format(x, f"0{d}b")[::-1].encode().translate(table)

    table = bytes.maketrans(b"01", bytes([0, 1]))
    rows = [mask() for _ in range(n)]
    raw = [unpack(r) for r in rows]
    weights = [r.bit_count() or 1 for r in rows]
    scale = max(weights)**2
    q = rng.getrandbits(d)
    query = unpack(q)
    k = 10
    t = clock()
    idx = BinaryIndex(rows, dimension=d)
    build = (clock()-t)/1000
    t = clock()
    unpacked = BinaryIndex(raw)
    ingest = (clock()-t)/1000
    print(f"n={n} d={d} uniform={uniform} mask_build_us={build:.1f} "
          f"dense_build_us={ingest:.1f}")
    for metric in ("dot", "cosine"):
        norm = metric == "cosine" and not uniform

        def dense(i):
            c = sum(map(mul, raw[i], query))
            return c*c*scale//weights[i] if norm else c

        def packed(i):
            c = (rows[i] & q).bit_count()
            return c*c*scale//weights[i] if norm else c

        scans = [
            lambda: nlargest(k, range(n), key=dense),
            lambda: nlargest(k, range(n), key=packed),
            lambda: sorted(range(n), key=packed, reverse=True)[:k],
            lambda: [i for i, _ in idx.search(q, k, metric)],
        ]
        gold = scans[0]()
        assert [i for i, _ in unpacked.search(query, k, metric)] == gold
        samples = [[] for _ in scans]
        for r in range(5):
            for offset in range(len(scans)):
                j = (r+offset) % len(scans)
                start = clock()
                result = scans[j]()
                samples[j].append((clock()-start)/1000)
                assert result == gold
        a, b, c, e = map(median, samples)
        print(f"  {metric} dense_us={a:.1f} packed_heap_us={b:.1f} "
              f"packed_sort_us={c:.1f} index_us={e:.1f} "
              f"dense/index={a/e:.2f}x packed_heap/index={b/e:.2f}x")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions must be enabled")
    trial(2048, 127)
    trial(2048, 768)
    trial(2048, 768, uniform=True)
