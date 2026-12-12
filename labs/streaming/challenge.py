"""Probe UTF-8 line and event readers on both sides of their batching cutoffs."""
import argparse
from base64 import b64encode
from collections import Counter
from hashlib import shake_256
import json
from random import Random
from statistics import median
from time import process_time_ns

if __package__:
    from . import bench, native
    from .bench_lines import _codec_lines
    from .lines import LineLimitError, iter_lines, _JSON
else:
    import bench
    import native
    from bench_lines import _codec_lines
    from lines import LineLimitError, iter_lines, _JSON


def windows(chunks, *, max_line_bytes=1 << 20):
    """Strict UTF-8, byte chunks, universal newlines, emit a partial last line."""
    if type(max_line_bytes) is not int or max_line_bytes < 0:
        raise ValueError("invalid byte limit")
    tail = bytearray()
    batch = min(max_line_bytes, 16384)
    skip = False
    for b in chunks:
        if not isinstance(b, bytes):
            raise TypeError("expected bytes")
        n = len(b)
        if not n:
            continue
        if n <= 128 and 10 not in b and 13 not in b:
            if len(tail) + n > max_line_bytes:
                raise LineLimitError("line exceeds max_line_bytes")
            skip = False
            tail.extend(b)
            continue
        i = int(skip and b[0] == 10)
        skip = False
        while i < n:
            # After a line, split dense stretches through a real separator.
            if i and n - i >= 256 and batch >= 256:
                hint = b[i:i + 256]
                sep = b"\n" if 10 in hint else b"\r" if 13 in hint else None
                if sep:
                    # One known delimiter suffices, even if another ends later.
                    end = min(n, i + batch)
                    j = b.rfind(sep, i, end) + 1
                    for row in b[i:j].splitlines():
                        yield row.decode()
                    i = j
                    if b[i - 1] == 13:
                        if i < n:
                            i += b[i] == 10
                        else:
                            skip = True
                    continue
            # Check disjoint windows through the last legal delimiter position.
            bound = min(n, i + max_line_bytes - len(tail) + 1)
            j, width = i, 4096
            while True:
                stop = min(bound, j + width)
                lf = b.find(b"\n", j, stop)
                cr = b.find(b"\r", j, stop if lf < 0 else lf)
                end = cr if cr >= 0 else lf
                if end >= 0 or stop == bound:
                    break
                j, width = stop, 4 * width
            if end < 0:
                if len(tail) + n - i > max_line_bytes:
                    raise LineLimitError("line exceeds max_line_bytes")
                tail.extend(b[i:])
                break
            if tail:
                tail.extend(b[i:end])
                line = tail.decode()
                tail.clear()
            else:
                line = b[i:end].decode()
            i = end + 1
            if cr >= 0:
                if i < n:
                    i += b[i] == 10
                else:
                    skip = True
            yield line
            del line
    if tail:
        yield tail.decode()


def direct(chunks, *, max_line_bytes=1 << 20):
    """Eager comparison for finite inputs. Must read through EOF first."""
    raw = b"".join(chunks)
    if 13 in raw:
        rows = raw.splitlines()
    else:
        rows = raw.split(b"\n")
        if not rows[-1]:
            rows.pop()
    if len(raw) <= max_line_bytes:
        yield from map(bytes.decode, rows)
        return
    for row in rows:
        if len(row) > max_line_bytes:
            raise LineLimitError("line exceeds max_line_bytes")
        yield row.decode()


def oracle(chunks, *, max_line_bytes):
    pending, cr = bytearray(), False
    for b in chunks:
        for c in b:
            eat = cr and c == 10
            cr = c == 13
            if eat:
                continue
            if c in (10, 13):
                yield pending.decode()
                pending.clear()
            elif len(pending) == max_line_bytes:
                raise LineLimitError
            else:
                pending.append(c)
    if pending:
        yield pending.decode()


def verify():
    rng = Random(8723)
    cases = [([b"x" * n + b"\r", b"", b"\nA\r\n\rZ"], cap)
             for n in (0, 1, 511, 512, 4095, 4096, 20479, 20480, 65536, 65537)
             for cap in (max(n - 1, 0), n, n + 1)]
    for n in (256, 1024, 16384):
        block = b"first\n" + (b"\rA\nB\r\n" * 4000)[:n - 1] + b"\r"
        for extra in (b"", b"\n", b"\r", b"\xff", b"x" * (n + 1)):
            cases.append(([block + extra, b"", b"\nnext"], n))
    for a, b in ((b"\n", b"\r"), (b"\r", b"\n")):
        block = b"start\n" + a + (b"x" + b) * 600 + b"\r"
        for cap in (255, 256, 257, 2048):
            cases.append(([block, b"", b"\n\nx\xff"], cap))
    special = "\ufeffA\u2028B\u0085C\u2029D\r\né\n🍀".encode()
    cases.extend(([special[:i], b"", special[i:]], 64) for i in range(len(special) + 1))
    for _ in range(192):
        raw = b"".join(rng.choices([b"", b"p", b"\r", b"\n", b"\r\n", b"\0",
                                  "μ🍊".encode(), b"\xff", b"\xc3"], k=33))
        w = rng.choice([1, 2, 7, 19, 64])
        cases.append(([raw[i:i + w] for i in range(0, len(raw), w)], rng.randrange(16)))

    def trace(method, chunks, cap):
        pulled, out = 0, []

        def src():
            nonlocal pulled
            for chunk in chunks:
                pulled += 1
                yield chunk

        try:
            for row in method(src(), max_line_bytes=cap):
                out.append((pulled, row))
        except (UnicodeDecodeError, LineLimitError) as exc:
            out.append((pulled, type(exc)))
        return out

    for chunks, cap in cases:
        truth = trace(oracle, chunks, cap)
        for method in (iter_lines, windows):
            if trace(method, chunks, cap) != truth:
                raise AssertionError((method.__name__, cap, list(map(len, chunks))))
        if [v for _, v in trace(direct, chunks, cap)] != [v for _, v in truth]:
            raise AssertionError(("direct", cap))
    print("delivery and failure traces", len(cases))


def fixture(sizes, endings):
    rows, wire = [], bytearray()
    for i, size in enumerate(sizes):
        body = b64encode(shake_256(str(i).encode()).digest(size)).decode()
        row = json.dumps(dict(seq=i, site="Bâle", sample=body), ensure_ascii=False)
        rows.append(row)
        wire.extend(row.encode())
        if i + 1 < len(sizes):
            wire.extend(endings[i % len(endings)])
    return bytes(wire), rows


def measure(label, sample, width, *, fresh_only=False):
    wire, rows = sample
    methods = [_codec_lines, iter_lines, windows, direct]
    chars, total = sum(map(len, rows)), sum(range(len(rows)))

    def blocks():
        return (wire[i:i + width] for i in range(0, len(wire), width))

    ready = tuple(blocks())
    for reader in methods:
        if list(reader(ready)) != rows:
            raise AssertionError((label, reader.__name__))
        if not fresh_only and list(reader((wire,))) != rows:
            raise AssertionError((label, "contiguous", reader.__name__))

    def first(f):
        stream = f(blocks())
        try:
            return len(next(stream))
        finally:
            stream.close()

    tests = [
        ("first", first, len(rows[0])),
        ("warm", lambda f: sum(map(len, f(ready))), chars),
        ("fresh", lambda f: sum(map(len, f(blocks()))), chars),
        ("json", lambda f: sum(_JSON.decode(x)["seq"] for x in f(blocks())), total),
        ("one", lambda f: sum(map(len, f((wire,)))), chars),
    ]
    if fresh_only:
        tests = [test for test in tests if test[0] == "fresh"]
    rng = Random(428)
    times = {f: {k: [] for k, _, _ in tests} for f in methods}
    for trial in range(6):
        rng.shuffle(methods)
        for f in methods:
            for key, work, expected in tests:
                repeat = 16 if key == "first" else 2
                start = process_time_ns()
                got = sum(work(f) for _ in range(repeat))
                elapsed = (process_time_ns() - start) / repeat
                if got != expected * repeat:
                    raise AssertionError((label, key, f.__name__))
                if trial:
                    times[f][key].append(elapsed / 1000)
    if fresh_only:
        ranked = sorted((median(v["fresh"]), f.__name__) for f, v in times.items())
        return "within 5%" if ranked[1][0] <= 1.05 * ranked[0][0] else ranked[0][1]
    print(label, len(wire), "bytes, chunks", width)
    for f, results in times.items():
        print(f"{f.__name__:14}", *(f"{median(v):9.2f}" for v in results.values()))


def sweep():
    print("Fastest fresh scan by source payload size, three endings and six chunk sizes")
    for size in (0, 48, 384, 3000, 18000):
        wins = Counter()
        count = (112 * 1024) // (48 + 4 * size // 3)
        for endings in ([b"\n"], [b"\r\n"], [b"\r", b"\n", b"\r\n"]):
            sample = fixture([size] * count, endings)
            for width in (7, 257, 4096, 65536, 65537, 131072):
                wins[measure("sweep", sample, width, fresh_only=True)] += 1
        print(size, dict(wins))


def sse_probe(compiled):
    methods = {"reference": bench.ReferenceParser, "python": bench.SSEParser}
    if compiled is not None:
        methods["native"] = compiled
    print("SSE median wall microseconds, five rotations,", *methods)
    for name, period in (("named", 1), ("keepalive", 32)):
        # Two-digit values keep 17-byte frames misaligned at both chunk sizes.
        rows = [("xy"[i % 2], str(10 + i % 90), "", None) for i in range(512)]
        data = b"".join(f"event:{kind}\ndata:{v}\n\n".encode() if i % period == 0
                        else b":keepalive\n\n" for i, (kind, v, _, _) in enumerate(rows))
        if bench.parse_sse(data) != rows[::period]:
            raise AssertionError(name)
        for width in (1023, 1024):
            result = bench.measure(bench.Case(name, data, width), methods, 5)
            print(name, width, *(round(r["wall_ms"] * 1000, 2) for r in result["results"].values()))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    native.options(cli)
    cli.add_argument("--sweep", action="store_true", help="also compare 90 fresh scans")
    args = cli.parse_args()
    verify()
    print("median CPU microseconds, five rounds, first+close / warm / fresh / fresh+JSON / one chunk")
    single = fixture([18000] * 12, [b"\n"])
    varied = fixture([5000 + i * 997 % 3500 for i in range(30)], [b"\r\n", b"\r", b"\n"])
    measure("LF", single, 65536)
    measure("LF", single, 65537)
    measure("mixed", varied, 32768)
    measure("short", fixture([7] * 1024, [b"\r\n"]), 4096)
    measure("fragmented", fixture([7] * 256, [b"\r\n"]), 7)
    with native.optional(args) as compiled:
        sse_probe(compiled)
    if args.sweep:
        sweep()
