"""Packed-record selection with a native substring competitor. Python 3.10+."""

from collections import Counter
from itertools import product
from random import Random


def _aligned(data, stride, key, work):
    start = 0
    while start < len(data):
        p = data.find(key, start)
        work["finds"] += 1
        work["span"] += (len(data) if p < 0 else p + len(key)) - start
        if p < 0:
            return
        work["aligned_tests"] += 1
        if p % stride == 0:
            yield p
        # An unaligned hit can overlap the next valid start.
        start = (p // stride + 1) * stride


def native(data, stride, keys, work):
    """Search full keys in place, merging the next aligned offset per key."""
    if len(keys) == 1:
        yield from _aligned(data, stride, keys[0], work)
        return
    work["set_inputs"] += len(keys)
    streams = [_aligned(data, stride, k, work) for k in dict.fromkeys(keys)]
    end = len(data)
    heads = [next(stream, end) for stream in streams]
    work["head_writes"] += len(heads)
    while True:
        p = min(heads)
        work["head_reads"] += len(heads)
        if p == end:
            return
        yield p
        i = heads.index(p)
        work["head_reads"] += i + 1
        heads[i] = next(streams[i], end)
        work["head_writes"] += 1


def _direct(data, stride, keys, work, start=0):
    work["prefix"] += (len(data) - start) // stride
    for p in range(start, len(data), stride):
        if data.startswith(keys, p):
            yield p


def _columns(keys, interior, work):
    width = len(keys[0])
    yield width - 1
    if width > 1:
        yield 0
    if interior and width >= 3:
        # Test just one interior lane after both edge pilots fail.
        if len(keys) > 1:
            for col in range(width - 2, max(0, width - 10), -1):
                for i in range(1, len(keys)):
                    work["key_pairs"] += 1
                    if keys[0][col] != keys[i][col]:
                        yield col
                        return
        yield width - 2


def _tile(data, stride, start, size, col, table, work):
    lane = data[start + col:start + size * stride:stride]
    flags = lane.translate(table)
    work["tiles"] += 1
    work["projected"] += len(lane)
    work["writes"] += len(lane) + len(flags)
    return flags, flags.count(b"\x01")


def project(data, stride, keys, work, interior):
    if len(data) < 256 * stride:
        yield from _direct(data, stride, keys, work)
        return
    for col in _columns(keys, interior, work):
        table = bytearray(256)
        for k in keys:
            table[k[col]] = 1
        work["tables"] += 1
        work["writes"] += 256 + len(keys)
        flags, hits = _tile(data, stride, 0, 256, col, table, work)
        if hits <= 16:
            break
        del flags, table
    else:
        yield from _direct(data, stride, keys, work)
        return

    start = 0
    while True:
        work["prefix"] += hits
        work["span"] += len(flags)
        work["finds"] += hits + 1
        j = flags.find(b"\x01")
        while j >= 0:
            p = start + j * stride
            if data.startswith(keys, p):
                yield p
            j = flags.find(b"\x01", j + 1)
        start += len(flags) * stride
        del flags
        if start == len(data):
            return
        size = min(2048, (len(data) - start) // stride)
        flags, hits = _tile(data, stride, start, size, col, table, work)
        if 16 * hits > size:
            yield from _direct(data, stride, keys, work, start)
            return


def select(data, stride, keys, method="interior", work=None):
    """Pick complete packed records for a tuple of at most eight byte keys."""
    if stride <= 0 or len(data) % stride:
        raise ValueError("invalid frame")
    if not keys or not data:
        return ()
    w = len(keys[0])
    if not (0 < w <= stride and len(keys) <= 8 and type(keys) is tuple
            and all(type(k) is bytes and len(k) == w for k in keys)):
        raise ValueError("invalid keys")
    if work is None:
        work = Counter()
    work["checked"] += len(keys)
    if method == "native":
        offsets = native(data, stride, keys, work)
    elif method == "direct":
        offsets = _direct(data, stride, keys, work)
    elif method in ("edges", "interior"):
        offsets = project(data, stride, keys, work, method == "interior")
    else:
        raise ValueError(method)
    view = memoryview(data)
    result = tuple(bytes(view[p:p + stride]) for p in offsets)
    work["out"] += len(result)
    work["output_bytes"] += len(result) * stride
    return result


def fixture(case, seed):
    rng = Random(seed).random
    base = 1 + int(rng() * 10000)
    start = int(rng() * 4096)
    step = 2 * int(rng() * 2048) + 1
    focus = int(rng() * 4096)

    def key(i):
        if case == "pixels":
            return bytes((17, i >> 8, i & 255, 255))
        slot = (i // 4) * 256 + i % 4 if case == "striped" else i
        value = (base << 24) + slot
        return (value if case == "nodes" else value << 16).to_bytes(8, "big")

    offsets = (0,) if case == "pixels" else (0, 1001, 2202, 3511)
    watched = tuple(key((focus + j) % 4096) for j in offsets)
    data = bytearray()
    for row in range(4096):
        i = (start + row * step) % 4096
        data.extend(key(i))
        if case != "pixels":
            if case in ("quiet", "striped"):
                dest = key((i + 1) % 4096)
            else:
                dest = watched[row % 4]
            data.extend(dest)
    return data, (4 if case == "pixels" else 16), watched


METHODS = ("direct", "native", "edges", "interior")


def check(data, stride, keys, totals, saved):
    original = bytes(data)
    rows = (original[p:p + stride] for p in range(0, len(data), stride))
    expected = tuple(row for row in rows if any(row[:len(k)] == k for k in keys))
    for method, work in zip(METHODS, totals):
        result = select(data, stride, keys, method, work)
        if result != expected or data != original or not all(type(r) is bytes for r in result):
            raise AssertionError(method)
        saved.append((result, expected))
    data.clear()


def alignment_checks():
    count = 0
    for seq in product(b"ab", repeat=8):
        data = bytearray(seq)
        for stride in (2, 4):
            for width in (1, stride):
                words = [bytes(t) for t in product(b"ab", repeat=width)]
                queries = [(w,) for w in words] + [(words[-1], words[0], words[0])]
                for keys in queries:
                    expected = select(data, stride, keys, "direct")
                    if select(data, stride, keys, "native") != expected:
                        raise AssertionError((data, stride, keys))
                    count += 1
    return count


def main():
    fields = ("checked", "set_inputs", "head_writes", "head_reads", "key_pairs",
              "tables", "tiles", "projected", "writes", "finds", "span",
              "aligned_tests", "prefix", "out", "output_bytes")
    print("case method", *fields)
    saved = []
    for case in ("pixels", "nodes", "pages", "quiet", "striped"):
        totals = [Counter() for _ in METHODS]
        for seed in (37, 109):
            check(*fixture(case, seed), totals, saved)
        for method, work in zip(METHODS, totals):
            print(case, method, *(work[f] for f in fields))

    extra = [Counter() for _ in METHODS]
    for raw, stride, keys in (
        (b"", 1, (b"a",)), (b"abc", 3, ()), (b"xaaa" + b"aaaa" * 3, 4, (b"aaaa",)),
        (b"ABxxABxxZZyy", 4, (b"ZZ", b"AB", b"AB")),
        (b"xZA0" * 256 + b"xQZ0" * 2048 + b"xZA0", 4, (b"xZA", b"xQA")),
        (b"A0" + b"p0" * 255 + b"A0" * 2048 + b"A1", 2, (b"A", b"A")),
    ):
        check(bytearray(raw), stride, keys, extra, saved)
    if any(reply != expected for reply, expected in saved):
        raise AssertionError("changed reply")
    print("Ordered results and saved replies passed. Alignment checks:", alignment_checks())


if __name__ == "__main__":
    main()
