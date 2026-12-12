"""Independent cost checks on irregular synthetic streams, without fitting."""
from random import Random
from statistics import median
from time import process_time_ns

if __package__:
    from .transfer import Columns, RankBlocks, IntervalIndex
else:
    from transfer import Columns, RankBlocks, IntervalIndex


def measure(fn, repeat):
    fn()
    times = []
    for _ in range(5):
        start = process_time_ns()
        for _ in range(repeat):
            fn()
        times.append((process_time_ns() - start) / repeat)
    return median(times)


def setup(construct):
    times = []
    for _ in range(8):
        t = process_time_ns()
        state = construct()
        times.append(process_time_ns() - t)
        del state
    return median(times[1:])


def calibrate(n):
    rng = Random(82817 + n)
    starts, t = [], -5 * n
    for i in range(n):
        t += rng.randrange(0, 19) if i % 11 else rng.randrange(18, 70)
        starts.append(t)
    rows = [(s, s + rng.randrange(1, 700 if i % 8 == 0 else 90))
            for i, s in enumerate(starts)]
    c = Columns(rows)
    s, e = c.starts, c.ends
    blocks = RankBlocks(c)
    index = IntervalIndex(rows)
    build = setup(lambda: IntervalIndex(zip(s[:], e[:])))
    summarize = setup(lambda: RankBlocks(c))
    print(f"n={n} incremental ns/row   index {build/n:.1f}   blocks {summarize/n:.1f}")
    print("rows      quote   scan ns   index ns   blocks ns")
    points = []
    for count in (8, 64, 256, 512, n):
        lo = (n - count) // 2
        q = c.locate(s[lo], s[lo + count - 1] + 1)
        left, right = q[:2]
        if c.scan(q) != index.query(left, right) or blocks.scan(q) != c.scan(q):
            raise AssertionError("different calibration answers")
        direct, _ = c.quote(q)
        t = measure(lambda: c.scan(q), 48)
        p = measure(lambda: index.query(left, right), 120)
        b = measure(lambda: blocks.scan(q), 120)
        points.append((direct, t))
        print(f"{count:4} {direct:10} {t:9.0f} {p:10.0f} {b:11.0f}")
    x0, y0 = points[0]
    x1, y1 = points[-1]
    print(f"Incremental ns per scan unit {(y1-y0)/(x1-x0):.2f}")


if __name__ == "__main__":
    for size in (1024, 2048):
        calibrate(size)
