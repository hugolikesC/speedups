"""Compare lazy UTF-8 lines with a buffered incremental codec on synthetic logs.

All chunks are in memory. Times exclude chunk construction and transport.
Both paths use strict UTF-8, universal newlines and emit a final partial line.
The codec baseline has no line limit. The candidate enforces its 1 MiB limit.
"""

from __future__ import annotations

import argparse
import codecs
import io
import json
import sys
import tracemalloc
from statistics import median
from time import perf_counter_ns

if __package__:
    from .lines import iter_lines
else:
    from lines import iter_lines


def _codec_lines(chunks):
    """Translate newlines across chunk boundaries and join fragments once."""
    decoder = io.IncrementalNewlineDecoder(codecs.getincrementaldecoder("utf-8")(), True)
    pending = []
    for chunk in chunks:
        text = decoder.decode(chunk)
        if not text:
            continue
        if "\n" not in text:
            pending.append(text)
            continue
        rows = text.split("\n")
        if pending:
            pending.append(rows[0])
            rows[0] = "".join(pending)
            pending.clear()
        tail = rows.pop()
        if tail:
            pending.append(tail)
        yield from rows
    pending.append(decoder.decode(b"", final=True))
    last = "".join(pending)
    if last:
        # An isolated final CR may have been held by the newline decoder.
        yield last.removesuffix("\n")


def _fixture(count, extra_payload_bytes):
    messages = ("café ready", "queue Δt 17ms", "東京 batch started", "done 🍀", "مرحبا")
    eols = ("\r\n", "\n", "\n", "\r")
    rows = []
    for i in range(count):
        payload = messages[i % len(messages)]
        if i == count // 2 and extra_payload_bytes:
            payload += "x"*extra_payload_bytes
        eol = eols[i % len(eols)] if i + 1 < count else ""
        rows.append(f"{i:06} INFO worker-{i%7} {payload}{eol}")
    return "".join(rows).encode("utf-8")


def _scan(method, chunks):
    return sum(map(len, method(chunks)))


def _first_input(method, chunks):
    pulled = 0

    def source():
        nonlocal pulled
        for part in chunks:
            pulled += len(part)
            yield part

    reader = method(source())
    try:
        next(reader)
        return pulled
    finally:
        reader.close()


def _peak(method, chunks):
    tracemalloc.start()
    try:
        _scan(method, chunks)
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def _case(chunks, expected, wire_bytes, repeats):
    methods = (("codec", _codec_lines), ("lines", iter_lines))
    for name, method in methods:
        if list(method(chunks)) != expected:
            raise AssertionError(f"{name} output differs from TextIOWrapper")
    scans = {name: [] for name, _ in methods}
    starts = {name: [] for name, _ in methods}
    # Validation warms both paths. Alternate the timed order to reduce drift.
    for i in range(repeats):
        for name, method in (methods if i % 2 == 0 else methods[::-1]):
            start = perf_counter_ns()
            _scan(method, chunks)
            scans[name].append(perf_counter_ns() - start)
    for i in range(max(11, repeats)):
        for name, method in (methods if i % 2 == 0 else methods[::-1]):
            start = perf_counter_ns()
            reader = method(chunks)
            next(reader)
            starts[name].append(perf_counter_ns() - start)
            reader.close()
    results = {}
    for name, method in methods:
        ns = max(1, median(scans[name]))
        results[name] = {
            "scan_ms": round(ns / 1e6, 6),
            "mib_s": round(wire_bytes * 1e9 / ns / (1 << 20), 3),
            "first_us": round(median(starts[name]) / 1e3, 3),
            "first_input_bytes": _first_input(method, chunks),
            "peak_python_bytes": _peak(method, chunks),
        }
    return {"chunks": len(chunks), "methods": results,
            "codec_over_lines_time": round(median(scans["codec"]) / max(1, median(scans["lines"])), 3)}


def benchmark(count=256, *, chunk_sizes=(1, 32, 4096, 16384), repeats=5, extra_payload_bytes=8192):
    """Return JSON-friendly measurements, with peak allocations timed separately."""
    chunk_sizes = tuple(chunk_sizes)
    if type(count) is not int or count < 1 or type(repeats) is not int or repeats < 1:
        raise ValueError("count and repeats must be positive integers")
    if not chunk_sizes or any(type(n) is not int or n < 1 for n in chunk_sizes):
        raise ValueError("chunk sizes must be positive integers")
    if tracemalloc.is_tracing():
        raise RuntimeError("run the benchmark outside an active tracemalloc session")
    if type(extra_payload_bytes) is not int or extra_payload_bytes < 0:
        raise ValueError("extra_payload_bytes must be a nonnegative integer")
    wire = _fixture(count, extra_payload_bytes)
    with io.TextIOWrapper(io.BytesIO(wire), encoding="utf-8", newline=None) as ref:
        expected = [line.removesuffix("\n") for line in ref]
    if len(expected) != count:
        raise AssertionError("incorrect synthetic record count")
    cases = []
    for size in chunk_sizes:
        chunks = tuple(wire[i:i+size] for i in range(0, len(wire), size))
        cases.append({"chunk_bytes": size, **_case(chunks, expected, len(wire), repeats)})
    return {
        "python": sys.version.split()[0],
        "config": {"count": count, "wire_bytes": len(wire), "repeats": repeats,
                   "first_repeats": max(11, repeats), "extra_payload_bytes": extra_payload_bytes},
        "method": "Median full scans and times to first yield on shared prebuilt chunks. "
                  "Separate tracemalloc peaks exclude input, chunking and retained output.",
        "baseline": "Incremental UTF-8 codec, universal newline translation, native split and "
                    "fragment list with one join. No input size limit.",
        "candidate": "iter_lines with default 1 MiB byte limit and strict UTF-8.",
        "ratio": "codec time / lines time. Above 1 means iter_lines completed sooner.",
        "cases": cases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=256)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--chunk-sizes", type=int, nargs="+", default=[1, 32, 4096, 16384])
    parser.add_argument("--extra-payload-bytes", type=int, default=8192)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        report = benchmark(args.count, chunk_sizes=args.chunk_sizes, repeats=args.repeats,
                           extra_payload_bytes=args.extra_payload_bytes)
    except (ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(report, indent=2, allow_nan=False))
        return
    print(f"{args.count} synthetic logs, {args.extra_payload_bytes} extra bytes on the middle row.")
    print(report["method"])
    print(report["baseline"])
    print(report["candidate"])
    print(report["ratio"])
    print(f"{'bytes/chunk':>11} {'reader':>7} {'scan ms':>10} {'MiB/s':>10}"
          f" {'first us':>10} {'input B':>9} {'peak B':>10} {'ratio':>7}")
    for case in report["cases"]:
        for name, row in case["methods"].items():
            ratio = f"{case['codec_over_lines_time']:.3f}" if name == "lines" else ""
            print(f"{case['chunk_bytes']:11} {name:>7} {row['scan_ms']:10.3f} {row['mib_s']:10.3f}"
                  f" {row['first_us']:10.3f} {row['first_input_bytes']:9}"
                  f" {row['peak_python_bytes']:10} {ratio:>7}")


if __name__ == "__main__":
    main()
