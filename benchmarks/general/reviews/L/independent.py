"""Range transfer probes. Optionally pass the reviewed experiment.py as argv[1]."""

from collections import Counter
from random import Random
import importlib.util
import sys


def rotate(q, x, y):
    return ((x, y), (-y, x), (-x, -y), (y, -x))[q]


def compose(first, second):
    q, u, v = second
    x, y = rotate(q, first[1], first[2])
    return (q + first[0]) % 4, x + u, y + v


def reference(items, width):
    if width:
        return b"".join(items)

    # Where do the origin and one unit east of it end up?
    def point(x, y):
        for q, u, v in items:
            for _ in range(q):
                x, y = -y, x
            x, y = x + u, y + v
        return x, y

    x, y = point(0, 0)
    u, v = point(1, 0)
    turn = ((1, 0), (0, 1), (-1, 0), (0, -1)).index((u - x, v - y))
    return turn, x, y


class Meter:
    def __init__(self, width):
        self.width = width
        self.empty = b"" if width else (0, 0, 0)
        self.w = Counter()

    def scan(self, data, lo, hi):
        n = hi - lo
        assert n > 0
        self.w["items"] += n
        self.w["scans"] += 1
        if self.width:
            if n == 1:
                return data[lo]
            if lo or hi != len(data):
                self.w["slice_refs"] += n
                data = data[lo:hi]
            value = b"".join(data)
            self.w["scan_bytes"] += len(value)
            return value
        value = data[lo]
        for i in range(lo + 1, hi):
            value = compose(value, data[i])
        return value

    def join(self, a, b):
        self.w["joins"] += 1
        if self.width:
            self.w["combine_bytes"] += len(a) + len(b)
            return a + b
        return compose(a, b)

    def finish(self, values, bulk):
        self.w["refs"] += len(values)
        if not values:
            return self.empty
        if self.width and bulk and len(values) > 1:
            self.w["bulk"] += 1
            value = b"".join(values)
            self.w["combine_bytes"] += len(value)
            return value
        it = iter(values)
        value = next(it)
        for piece in it:
            value = self.join(value, piece)
        return value


def direct(data, jobs, m):
    for a, b, payload, lo, hi in jobs:
        if a != b or payload:
            data[a:b] = payload
        yield m.scan(data, lo, hi) if lo < hi else m.empty


def online(data, jobs, m, bulk=True, block=128):
    """One-pass competitor. Retain only complete absolute blocks requested so far."""
    cache = {}
    missing = object()
    w = m.w
    for a, b, payload, lo, hi in jobs:
        if a != b or payload:
            if b - a != len(payload):
                # A shift can change the alignment of every later block.
                victims = [p for p in cache if p + block > a]
                w["invalidations"] += len(cache)
                w["victim_refs"] += len(victims)
            else:
                victims = range(a // block * block, b, block)
                w["invalidations"] += len(victims)
            for p in victims:
                if cache.pop(p, missing) is not missing:
                    w["drops"] += 1
            data[a:b] = payload

        values = []
        while lo < hi:
            w["routes"] += 1
            end = min(hi, (lo // block + 1) * block)
            if end - lo < block:
                value = m.scan(data, lo, end)
            else:
                w["lookups"] += 1
                value = cache.get(lo, missing)
                if value is not missing:
                    w["hits"] += 1
                else:
                    value = cache[lo] = m.scan(data, lo, end)
                    w["stores"] += 1
                    w["slots"] = max(w["slots"], len(cache))
            values.append(value)
            lo = end
        yield m.finish(values, bulk)


def previous(data, jobs, m):
    """Reuse the last fixed-width reply itself. No queue lookahead or partition."""
    width, w = m.width, m.w

    def assemble(x, y, old, a, b, patch, lo, hi):
        if hi == lo:
            return b""
        if x == y or hi == lo + 1:
            return m.scan(data, lo, hi)

        # Map the two surviving sides of the edit into current coordinates.
        shift = len(patch) - (b - a)
        spans = ((x, min(a, y), 0), (max(x, b), y, shift)) if a != b or patch else ((x, y, 0),)
        hits = []
        for left, right, delta in spans:
            w["intersections"] += 1
            u, v = max(lo, left + delta), min(hi, right + delta)
            if u >= v:
                continue
            w["hits"] += 1
            if v - u == hi - lo == y - x:
                w["aliases"] += 1
                return old
            hits.append((u, v, (u - delta - x) * width))
        if not hits:
            return m.scan(data, lo, hi)

        # Fresh rows and byte views share a single final allocation.
        buffers = []

        def gap(start, end):
            n = end - start
            if n > 0:
                if n == 1:
                    buffers.append(data[start])
                else:
                    buffers.extend(data[start:end])
                    w["slice_refs"] += n
                w["scans"] += 1
                w["items"] += n

        for u, v, offset in hits:
            gap(lo, u)
            n = (v - u) * width
            buffers.append(memoryview(old)[offset:offset+n])
            w["views"] += 1
            w["view_bytes"] += n
            lo = v
        gap(lo, hi)
        w["refs"] += len(buffers)
        w["bulk"] += 1
        result = b"".join(buffers)
        w["combine_bytes"] += len(result)
        return result

    x = y = 0
    old = b""
    w["slots"] = 1
    for a, b, patch, lo, hi in jobs:
        if a != b or patch:
            data[a:b] = patch
        old = assemble(x, y, old, a, b, patch, lo, hi)
        x, y = lo, hi
        w["stores"] += 1
        w["peak_reply"] = max(w["peak_reply"], len(old))
        yield old


def copy_budget(jobs, parts):
    """Exact output construction in row units for positive fixed-width records."""
    assembly = direct_rows = seen = multiple = 0
    for size, mask in parts:
        multiple |= seen & mask
        seen |= mask
        if size > 1:
            assembly += size
    for i, (_, _, _, lo, hi) in enumerate(jobs):
        if hi - lo > 1:
            direct_rows += hi - lo
        if multiple & (1 << i):
            assembly += hi - lo
    return assembly, direct_rows


def bulk_plan(data, jobs, parts, m, gate):
    """Gather reusable summaries in order, then materialize each reply just once."""
    w = m.w
    if gate:
        w["budget"] += len(parts) + len(jobs)
        assembly, whole = copy_budget(jobs, parts)
        if assembly >= whole:
            w["bypass"] = 1
            yield from direct(data, jobs, m)
            return

    routes = [[] for _ in jobs]
    for i, (_, mask) in enumerate(parts):
        w["pieces"] += 1
        while mask:
            bit = mask & -mask
            routes[bit.bit_length() - 1].append(i)
            w["routes"] += 1
            mask -= bit

    w["slots"] = len(parts)
    missing = object()
    cache = [missing] * len(parts)
    for turn, (a, b, payload, lo, hi) in enumerate(jobs):
        if a != b or payload:
            data[a:b] = payload
        values = []
        for i in routes[turn]:
            size, mask = parts[i]
            w["lookups"] += 1
            value = cache[i]
            if value is missing:
                value = m.scan(data, lo, lo + size)
                if mask >> (turn + 1):
                    cache[i] = value
                    w["stores"] += 1
            else:
                w["hits"] += 1
            values.append(value)
            lo += size
        assert lo == hi
        yield m.finish(values, True)


def planned(subject, data, jobs, m, mode):
    # Use the actual planner once. Keep its scratch costs separate from replay.
    audit = subject._Audit()
    parts = subject._choose(len(data), jobs, 32, audit)
    w = m.w
    w["headers"] = len(jobs) if 2 <= len(jobs) <= 8 else 0
    w["scratch"] = len(audit)
    w["probes"], w["rewrites"], w["shifts"] = audit.probes, audit.rewrites, audit.shifts
    w["candidates"] = len(audit.candidate)
    w["intersections"] = 2 if len(jobs) == 2 and audit.candidate else 0
    if parts is None:
        w["bypass"] = 1
        return direct(data, jobs, m)
    if mode != "planned":
        return bulk_plan(data, jobs, parts, m, mode == "gate")
    # These counts follow from complete reads without early exits.
    w["slots"] = len(parts)
    w["routes"] = len(parts) * sum(lo != hi for _, _, _, lo, hi in jobs)
    w["stores"] = sum(mask.bit_count() > 1 for _, mask in parts)
    w["lookups"] = sum(mask.bit_count() for _, mask in parts)
    w["hits"] = w["lookups"] - len(parts)
    return subject._replay(data, jobs, m.scan, m.join, m.empty, parts)


def examples():
    commands = [((i * 13 + i // 7) % 4, i % 31 - 15, i % 11 - 5) for i in range(2304)]
    jobs = [(0, 0, (), 64, 2048), (1536, 1538, ((1, 8, 3), (0, 2, 0)), 32, 2070),
            (930, 930, ((3, 2, -7),), 0, 2060), (1905, 1911, (), 48, 2100),
            (80, 81, ((2, 5, -1),), 0, 2120), (0, 0, (), 100, 2190)]
    yield "transforms", commands, jobs, 0
    long = [(i * 211, i * 211 + 1, ((i % 4, i, -9),), 0, len(commands)) for i in range(9)]
    yield "nine", commands, long, 0

    rows = [i.to_bytes(2, "little") * 32 for i in range(2048)]
    n = len(rows)
    for length in (2, 4, 8):
        jobs = [(0, 0, (), 0, n)]
        for i in range(1, length):
            at = n - 4 * i
            jobs.append((at, at + 1, (bytes([i]) * 64,), 0, n))
        yield f"raster-{length}", rows, jobs, 64
    # Inspect single panels while updating the footer, then preview the sheet.
    panels = [(n - 1 - i, n - i, (bytes([i]) * 64,), p * 512, (p + 1) * 512)
              for i, p in enumerate((0, 1, 2, 0, 1, 2, 3))]
    yield "panels", rows, panels + [(0, 0, (), 0, n)], 64
    followed = [(0, 0, (bytes([i]) * 64,), 129 + i, 1153 + i) for i in range(6)]
    yield "follow", rows, followed, 64


def make_stream(mode, subject, data, jobs, m):
    if mode == "direct":
        return direct(data, jobs, m)
    if mode == "previous":
        return previous(data, jobs, m)
    if mode.startswith("block"):
        size = int(mode.split("@")[1]) if "@" in mode else 128
        return online(data, jobs, m, mode != "block-fold", size)
    if mode == "public":
        return subject.coalesce(data, jobs, m.scan, m.join, m.empty)
    return planned(subject, data, jobs, m, mode)


def verify(initial, jobs, width, subject, report=False):
    modes = ["direct", "blocks"]
    if width:
        assert all(type(row) is bytes and len(row) == width for row in initial)
        assert all(type(row) is bytes and len(row) == width for _, _, patch, _, _ in jobs for row in patch)
        modes += ["block-fold", "previous"]
    else:
        modes += ["blocks@16", "blocks@32", "blocks@64", "blocks@256"]
    if subject is not None:
        modes += ["planned", "public"]
        if width:
            modes += ["bulk", "gate"]
    samples = {}
    for mode in modes:
        m, live, oracle = Meter(width), initial.copy(), initial.copy()
        it = make_stream(mode, subject, live, jobs, m)
        held = []
        assert live == initial
        for a, b, payload, lo, hi in jobs:
            assert 0 <= a <= b <= len(oracle)
            if a != b or payload:
                m.w["removed"] += b - a
                m.w["added"] += len(payload)
                if len(payload) != b - a:
                    m.w["tail"] += len(oracle) - b
                oracle[a:b] = payload
            assert 0 <= lo <= hi <= len(oracle)
            want = reference(oracle[lo:hi], width)
            got = next(it)
            assert type(got) is type(want) and got == want and live == oracle
            held.append((got, want))
        marker = object()
        assert next(it, marker) is marker
        del it
        assert all(got == want for got, want in held)
        w = samples[mode] = m.w
        if width:
            w["bytes"] = w["scan_bytes"] + w["combine_bytes"]
        else:
            w["compositions"] = w["items"] - w["scans"] + w["joins"]
        if mode == "public":
            for key in ("items", "scans", "joins", "bytes", "compositions"):
                assert w[key] == samples["planned"][key]
        elif report:
            print(mode, " ".join(f"{k}={w[k]}" for k in sorted(w) if w[k]))
    if width:
        assert samples["previous"]["bytes"] <= samples["direct"]["bytes"]
        assert samples["previous"]["items"] <= samples["direct"]["items"]
    if width and subject is not None:
        bound = min(samples["direct"]["bytes"], samples["bulk"]["bytes"])
        assert samples["gate"]["bytes"] == bound
    return samples


def additional_checks(subject):
    # Exhaust all before/after reads and edit positions on short lists.
    def windows(n):
        return [(i, j) for i in range(n + 1) for j in range(i, n + 1)]

    count = 0
    for n in range(4):
        rows = [bytes([i]) * 3 for i in range(n)]
        for a, b in windows(n):
            for patch in ((), (b"abc",), (b"mno", b"xyz")):
                after = rows[:a] + list(patch) + rows[b:]
                for x, y in windows(n):
                    for u, v in windows(len(after)):
                        jobs = [(0, 0, (), x, y), (a, b, patch, u, v)]
                        live, m = rows.copy(), Meter(3)
                        results = list(previous(live, jobs, m))
                        assert results == [b"".join(rows[x:y]), b"".join(after[u:v])]
                        assert live == after and all(type(r) is bytes for r in results)
                        assert m.w["items"] <= y - x + v - u
                        count += 1
    print("Two-read boundary cases", count)

    # Exercise the copy rule even without an external planner. The partition
    # for this tiny example is given explicitly and contributes no evidence
    # about the work necessary to discover a partition.
    rows = [bytes([i]) for i in range(8)]
    first = (0, 0, (), 0, 4)
    full = (0, 0, (), 0, 8)
    for jobs, parts, expected in [
        ([first] * 3 + [full], [(4, 15), (4, 8)], 16),
        ([full, (6, 7, (b"q",), 0, 8)], [(6, 3), (1, 1), (1, 2), (1, 3)], 16),
    ]:
        m = Meter(1)
        got = list(bulk_plan(rows.copy(), jobs, parts, m, True))
        assert got == list(direct(rows.copy(), jobs, Meter(1)))
        assert m.w["scan_bytes"] + m.w["combine_bytes"] == expected

    # Differentiate mixed, partial, empty and nonconsecutive overlapping reads.
    rng = Random(58)
    rows = [i.to_bytes(2, "big") for i in range(1025)]
    selected = 0
    for case in range(32):
        jobs = []
        n = len(rows)
        for i in range(2 + case % 8):
            a = rng.randrange(n + 1)
            b = min(n, a + rng.randrange(6))
            patch = tuple(rng.randrange(65536).to_bytes(2, "big") for _ in range(rng.randrange(7)))
            n += len(patch) - (b - a)
            lo, hi = rng.randrange(160), n - rng.randrange(160)
            jobs.append((a, b, patch, lo, lo if (i + case) % 13 == 0 else hi))
        metrics = verify(rows, jobs, 2, subject)
        if subject is not None:
            selected += 1 - metrics["planned"]["bypass"]
    if subject is not None:
        print("Plans selected in 32 mixed queues", selected)


def main(subject):
    if not __debug__:
        raise RuntimeError("checks require assertions")
    additional_checks(subject)
    for name, initial, jobs, width in examples():
        print(name, len(jobs), "requests")
        verify(initial, jobs, width, subject, True)
    verify([b"a", b"b"], [(0, 2, (), 0, 0), (0, 0, (b"c",), 0, 1)], 1, subject)
    print("All ordered replies, retained values and visible mutations matched.")


if __name__ == "__main__":
    target = None
    if len(sys.argv) > 1:
        spec = importlib.util.spec_from_file_location("range_subject", sys.argv[1])
        target = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(target)
    main(target)
