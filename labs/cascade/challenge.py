"""Exact counts with a lane, a time interval and an unsorted integer interval."""
from array import array
from bisect import bisect_left
from collections import defaultdict
from functools import partial
from itertools import accumulate
from json import loads
from math import ceil, isqrt
from operator import itemgetter, or_
from pathlib import Path
from random import Random
from statistics import median
from sys import byteorder
from time import process_time_ns as clock

if __package__:
    from . import table
else:
    import table


def bit_planes(ranks, bits):
    """Pack rank zero bits. Each swap transposes one level in 8 x 8 tiles."""
    width = (len(ranks) + 7) // 8
    full = (1 << len(ranks)) - 1
    raw = array("H" if bits <= 16 else "Q", ranks)
    if byteorder == "big":
        raw.byteswap()
    data = raw.tobytes()
    planes = []
    for shift in range(0, bits, 8):
        x = int.from_bytes(data[shift // 8::raw.itemsize], "little")
        for d, m in ((7, 0x00AA00AA00AA00AA), (14, 0x0000CCCC0000CCCC), (28, 0x00000000F0F0F0F0)):
            swap = (x ^ (x >> d)) & int.from_bytes(m.to_bytes(8, "little") * width, "little")
            x ^= swap ^ (swap << d)
        buf = x.to_bytes(8 * width, "little")
        for i in range(min(8, bits - shift)):
            planes.append(full ^ int.from_bytes(buf[i::8], "little"))
    return planes, full, width


def digit_index(ranks, span):
    """Tabulate all comparisons for each half of the binary representation."""
    planes, full, width = bit_planes(ranks, (span - 1).bit_length())
    split = len(planes) // 2
    mask = (1 << split) - 1

    def prefixes(group):
        out = [0]
        for zero in group:
            out = [p & zero for p in out] + [p | zero for p in out]
        return out

    high = prefixes(planes[split:])[:(span + mask) >> split] + [full]
    low = prefixes(planes[:split])

    def below(k):
        if k == span:
            return full
        q = k >> split
        return high[q] | (high[q + 1] & low[k & mask])

    return below, width * (len(high) + len(low))


def binary_index(ranks, span):
    """Run the same exact comparison from low to high bits at query time."""
    planes, full, width = bit_planes(ranks, (span - 1).bit_length())

    def below(k):
        if k == span:
            return full
        result = 0
        for zero in planes:
            result = result | zero if k & 1 else result & zero
            k >>= 1
        return result

    return below, width * (len(planes) + 1)


def full_index(ranks, distinct):
    """One prefix per distinct value. Only suitable for small tables."""
    bins = [0] * distinct
    for i, rank in enumerate(ranks):
        bins[rank] |= 1 << i
    prefixes = list(accumulate(bins, or_, initial=0))
    return prefixes.__getitem__, ((len(ranks) + 7) // 8) * len(prefixes)


def scan(values, i, j, lo, hi):
    hits = 0
    for value in values[i:j]:
        if lo <= value < hi:
            hits += 1
    return hits


def direct(rows):
    """Use the supplied time order with no index construction."""
    tick = itemgetter("t")

    def count(query):
        lane, a, b, lo, hi = query
        i = bisect_left(rows, a, key=tick)
        j = bisect_left(rows, b, i, key=tick)
        hits = 0
        for row in rows[i:j]:
            if row["lane"] == lane and lo <= row["delta"] < hi:
                hits += 1
        return hits

    return count, 0


def blocked(values):
    step = 2 * (1 + isqrt(len(values) - 1))
    blocks = [sorted(values[i:i + step]) for i in range(0, len(values), step)]

    def count(i, j, lo, hi):
        first, last = (i + step - 1) // step, j // step
        if first >= last:
            return scan(values, i, j, lo, hi)
        hits = scan(values, i, first * step, lo, hi) + scan(values, last * step, j, lo, hi)
        for block in blocks[first:last]:
            left = bisect_left(block, lo)
            hits += bisect_left(block, hi, left) - left
        return hits

    return count, 0


def ordered(values):
    positions = sorted(range(len(values)), key=values.__getitem__)
    keys = list(map(values.__getitem__, positions))

    def count(i, j, lo, hi):
        if j - i <= 8:
            return scan(values, i, j, lo, hi)
        x = bisect_left(keys, lo)
        y = bisect_left(keys, hi, x)
        if y - x < j - i:
            return scan(positions, x, y, i, j)
        return scan(values, i, j, lo, hi)

    return count, 0


def masked(values, encode):
    origin = min(values)
    span = max(values) - origin + 1
    keys = None
    if encode is full_index or span > min(32 * len(values), 65536):
        keys = sorted(set(values))
        rank = {v: i for i, v in enumerate(keys)}
        ranks = list(map(rank.__getitem__, values))
        span = len(keys)
    else:
        ranks = [v - origin for v in values]
    below, size = encode(ranks, span)

    def count(i, j, lo, hi):
        if j - i <= 8:
            return scan(values, i, j, lo, hi)
        if keys is None:
            x, y = max(lo - origin, 0), min(hi - origin, span)
        else:
            x = bisect_left(keys, lo)
            y = bisect_left(keys, hi, x)
        if x >= y:
            return 0
        band = below(y) ^ below(x)
        return (band & ((1 << j) - (1 << i))).bit_count()

    return count, size


def lanes(rows, prepare):
    groups = defaultdict(lambda: ([], []))
    for row in rows:
        times, values = groups[row["lane"]]
        times.append(row["t"])
        values.append(row["delta"])
    payload = 0
    index = {}
    for lane, (times, values) in groups.items():
        # A lane this small can never use an indexed comparison.
        run, size = (partial(scan, values), 0) if len(values) <= 8 else prepare(values)
        index[lane] = times, run
        payload += size

    def count(query):
        lane, a, b, lo, hi = query
        data = index.get(lane)
        if not data or lo >= hi or a >= b:
            return 0
        times, run = data
        i = bisect_left(times, a)
        j = bisect_left(times, b, i)
        return run(i, j, lo, hi) if i < j else 0

    return count, payload


def cascade(rows, ranged=()):
    tab = table.Table(rows, schema={"lane": str, "t": int, "delta": int},
                      indexed=("lane",), monotone=("t",), ranged=ranged)

    def count(query):
        lane, a, b, lo, hi = query
        return tab.count(where=(("lane", "eq", lane), ("t", "ge", a), ("t", "lt", b),
                                ("delta", "ge", lo), ("delta", "lt", hi)))

    return count, 0


def bitmap(encode):
    return lambda rows: lanes(rows, lambda values: masked(values, encode))


METHODS = {
    "direct": direct, "Cascade": cascade,
    "blocks": lambda r: lanes(r, blocked), "shorter": lambda r: lanes(r, ordered),
    "binary": bitmap(binary_index), "two digits": bitmap(digit_index),
    "all prefixes": bitmap(full_index),
}


def reference(rows, query):
    lane, a, b, lo, hi = query
    return sum(1 for r in rows if r["lane"] == lane and a <= r["t"] < b and lo <= r["delta"] < hi)


def check():
    # Check every prefix mask, including beyond a byte and above the final key.
    rng = Random(360)
    for span in (1, 2, 15, 16, 17, 255, 256, 257):
        ranks = list(range(span)) + [0, span - 1]
        rng.shuffle(ranks)
        for encode in (binary_index, digit_index, full_index):
            below, _ = encode(ranks, span)
            for k in range(span + 1):
                if below(k) != sum(1 << i for i, v in enumerate(ranks) if v < k):
                    raise AssertionError((encode.__name__, span, k))
    # Tied timestamps and sparse signed values exercise both query paths.
    rows = sorted((dict(t=i // 2, lane=str(d), delta=(i * 7 % d - 4) * 2**91)
                   for n, d in [(1, 2), (64, 8), (65, 9), (66, 10), (67, 1)]
                   for i in range(n)), key=lambda r: r["t"])
    cases = [(str(d), a, b, u * 2**91, v * 2**91 + 1) for d in (1, 2, 8, 9, 10, 11)
             for a, b in [(-1, 40), (31, 32), (32, 33), (33, 34), (1, 1), (34, 1)]
             for u, v in [(-5, 6), (-4, -4), (0, 1), (4, 4), (2, -2), (7, 8)]]
    cases.extend([("9", -1, 40, 0, 0), ("8", 0, 32, -(2**98), -(2**91))])
    for data in ([], rows):
        expected = [reference(data, q) for q in cases]
        for name, build in METHODS.items():
            count, _ = build(data)
            verify([count(q) for q in cases], expected, name)
    print(f"{2 * len(cases)} boundary queries checked across all methods")


def verify(got, expected, name):
    if got != expected or any(type(x) is not int for x in got):
        raise AssertionError(name)


def check_record():
    data = loads(Path(table.__file__).with_name("sample.json").read_text(encoding="utf-8"))

    def medians(record, field, reported):
        values = {k: median(v) for k, v in record[field].items()}
        if values != record[reported]:
            raise AssertionError(field)
        return values

    build = medians(data, "build_samples_ns", "median_build_ns")["table"]
    mixed = medians(data, "fresh_batch_samples_ns", "median_fresh_batch_ns")
    if mixed["scan"] / mixed["table"] != data["fresh_scan_over_table"]:
        raise AssertionError("mixed ratio")
    for name, task in data["tasks"].items():
        times = medians(task, "samples_ns_per_query", "median_ns_per_query")
        saved = times["scan"] - times["table"]
        recover = ceil(build / saved) if saved > 0 else None
        if (times["scan"] / times["table"] != task["scan_over_table"]
                or recover != task["queries_to_recover_table_build"]):
            raise AssertionError(name)
    print("Recorded medians, scan ratios and break-even estimates checked")


def benchmark():
    rnd, order = Random(5719), Random(135)
    rows = [dict(t=i // 4, lane=rnd.choice("AAAABBCD"),
                 delta=rnd.randrange(-5000, 5001) + rnd.randrange(-5000, 5001))
            for i in range(8192)]
    print("CPU medians, 5 rounds, 192 queries per batch")
    for n, case in [(8192, "wide"), (8192, "one tick"), (256, "wide"),
                    (8192, "thin band"), (2048, "64 lanes")]:
        methods = METHODS.copy()
        if case == "thin band":
            methods["Cascade"] = lambda r: cascade(r, ("delta",))
        data = rows[:n]
        if case == "64 lanes":
            data = [dict(row, lane=str(rnd.randrange(64))) for row in data]
        queries = []
        for _ in range(192):
            r = rnd.choice(data)
            a, b = ((rnd.randrange(n // 16), rnd.randrange(3 * n // 16, n // 4 + 1))
                    if case != "one tick" else (r["t"], r["t"] + 1))
            lo, hi = ((r["delta"] - 4, r["delta"] + 4) if case == "thin band"
                      else (rnd.randrange(-6000, -1000), rnd.randrange(1000, 6000)))
            queries.append((r["lane"], a, b, lo, hi))
        expected = {q: reference(data, q) for q in queries}
        print(n, case, "hits", sum(expected[q] for q in queries))
        stats = defaultdict(list)
        names = list(methods)
        for _ in range(5):
            order.shuffle(queries)
            order.shuffle(names)
            answers = [expected[q] for q in queries]
            start_queries, rest = queries[:4], queries[4:]
            for name in names:
                start = clock()
                count, size = methods[name](data)
                built = clock()
                first = [count(q) for q in start_queries]
                early = clock()
                tail = [count(q) for q in rest]
                end = clock()
                again = [count(q) for q in queries]
                done = clock()
                verify(first + tail, answers, name)
                verify(again, answers, name)
                stats[name].append(((built - start) / 1e6, (early - start) / 1e6, (end - start) / 1e6,
                                    (done - end) / (len(queries) * 1000), size))
                del count, first, tail, again
        print("method        build_ms   fresh4_ms   fresh192_ms   warm_us/query   nominal_mask_B")
        for name in METHODS:
            build, early, fresh, warm, size = map(median, zip(*stats[name]))
            print(f"{name:12} {build:9.3f} {early:11.3f} {fresh:13.3f} {warm:15.3f} {size or '-':>16}")


if __name__ == "__main__":
    check_record()
    check()
    benchmark()
