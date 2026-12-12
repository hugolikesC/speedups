"""Reproduce local SSE throughput and first-aggregate measurements.

The default needs only the standard library. Add --native for the local
CPython extension. Nothing is downloaded. Input bytes are identical for
all methods within a case, and reference outputs are checked before timing.
"""

from __future__ import annotations

import argparse
import json
import platform
from statistics import median
from time import perf_counter_ns, process_time_ns
from typing import NamedTuple

if __package__:
    from . import fixtures, latency, native
    from .consumer import FeedConsumer
    from .reference import ReferenceParser, parse_sse
    from .sse import SSEParser
else:
    import fixtures
    import latency
    import native
    from consumer import FeedConsumer
    from reference import ReferenceParser, parse_sse
    from sse import SSEParser


class Case(NamedTuple):
    name: str
    raw: bytes
    size: int
    selected: frozenset[str] | None = None
    reduce: bool = False


def workloads(count):
    yield Case("data LF", fixtures.text_stream(count, named=False), 4096)
    yield Case("named LF", fixtures.mixed_stream(count), 4096)
    yield Case("named CRLF", fixtures.mixed_stream(count, eol=b"\r\n"), 4096)
    yield Case("short chunks", fixtures.mixed_stream(count), 17)
    # Mixed delimiters and multi-line data exercise the general field path.
    control = b": open\r\nretry: 1500\r\n\r\n"
    stream = b"".join(
        f"id: {i}\nevent: log\r\ndata: host-{i % 17}\rdata: 温度 {20+i%7}\r\r".encode()
        for i in range(count)
    )
    yield Case("multiline + ID", control + stream, 512)
    raw = b"".join(
        b"event: " + (b"alarm" if i % 100 == 0 else b"sample")
        + b"\ndata: " + str(i).encode() + b"\n\n" for i in range(count)
    )
    yield Case("select alarms", raw, 4096, frozenset({"alarm"}))
    # An intentionally different size distribution, normalized by input bytes.
    payload = ("αβ" * 16384).encode()
    yield Case("64 KiB lines", (b"data: " + payload + b"\n\n") * max(1, count // 512), 113)
    yield Case("metrics + JSON", fixtures.metrics_stream(count), 4096, reduce=True)


def _run(factory, pieces, case, *, verify=False):
    """Count events or perform the same JSON work for all backends.

    All methods filter on a final event name before materializing an
    output record. No benchmark decodes unselected JSON.
    """
    names = case.selected
    p = factory() if names is None else factory(events=names)
    agg = FeedConsumer() if case.reduce else None
    seen = [] if verify else None
    n = 0
    for chunk in pieces:
        batch = p.feed(chunk)
        if agg is not None:
            for event in batch:
                agg.accept(event)
        if seen is not None:
            seen.extend(batch)
        n += len(batch)
    if p.finish():
        raise RuntimeError("unexpected event at EOF")
    value = agg.finish() if agg is not None else n
    return (seen, value) if verify else value


def _summary(pairs, size, count, ref):
    walls, cpu = zip(*pairs)
    elapsed = median(walls)
    return {
        "wall_ms": round(elapsed / 1e6, 6),
        "cpu_ms": round(median(cpu) / 1e6, 6),
        "min_ms": round(min(walls) / 1e6, 6),
        "max_ms": round(max(walls) / 1e6, 6),
        "mib_per_s": round(size * 1e9 / (elapsed * 2**20), 3),
        "input_events_per_s": round(count * 1e9 / elapsed),
        "speed_vs_reference": round(ref / elapsed, 4),
    }


def measure(case, methods, repeats):
    parts = tuple(fixtures.chunks(case.raw, case.size))
    truth = parse_sse(case.raw)
    expected = truth if case.selected is None else [e for e in truth if e.event in case.selected]
    oracle = len(expected)
    if case.reduce:
        baseline = FeedConsumer()
        for event in expected:
            baseline.accept(event)
        oracle = baseline.finish()

    samples = {name: [] for name in methods}
    for name, factory in methods.items():
        result, score = _run(factory, parts, case, verify=True)
        if result != expected or score != oracle:
            raise RuntimeError(f"{name} disagrees with the oracle for {case.name}")
    # One additional plain warmup, then rotate order to distribute drift.
    order = list(methods.items())
    for trial in range(repeats + 1):
        for name, factory in order:
            tick = process_time_ns()
            start = perf_counter_ns()
            score = _run(factory, parts, case)
            elapsed = perf_counter_ns() - start
            cost = process_time_ns() - tick
            if score != oracle:
                raise RuntimeError(f"{name} returned a different result during timing")
            if trial:
                samples[name].append((elapsed, cost))
        order.append(order.pop(0))
    ref = median(t for t, _ in samples["reference"])
    return {
        "workload": case.name, "input_events": len(truth), "output_events": len(expected),
        "bytes": len(case.raw), "chunk_bytes": case.size, "chunks": len(parts),
        "results": {key: _summary(v, len(case.raw), len(truth), ref) for key, v in samples.items()},
    }


def benchmark(count=2048, repeats=7, *, compiled=None, latency_cases=True):
    if count < 1 or repeats < 1:
        raise ValueError("count and repeats must be positive")
    methods = {"reference": ReferenceParser, "python": SSEParser}
    if compiled is not None:
        methods["native"] = compiled
    report = {
        "platform": {
            "python": platform.python_version(),
            "implementation": platform.python_implementation(),
            "os": platform.system(), "architecture": platform.machine(),
        },
        "description": "local synthetic events, median elapsed time, rotating order",
        "events": count, "repeats": repeats, "warmups": 1,
        "cases": [measure(case, methods, repeats) for case in workloads(count)],
    }
    if latency_cases:
        report["latency"] = latency.benchmark(repeats=repeats)
    return report


def display(report):
    env = report["platform"]
    print(env["implementation"], env["python"], env["os"], env["architecture"])
    print("Local synthetic feeds, median of", report["repeats"], "runs, elapsed milliseconds.")
    print("Reference uses incremental UTF-8 and native text splitting. Ratio is reference / candidate.")
    if "native_setup_ms" in report:
        print("One-time", report["native_setup_mode"], f"{report['native_setup_ms']:.2f} ms",
              "outside the timed loop.")
    print(f"{'case':<17} {'chunk':>6} {'in':>6} {'out':>6} {'parser':<10} "
          f"{'wall ms':>9} {'CPU ms':>9} {'MiB/s':>10} {'ratio':>7}")
    for case in report["cases"]:
        for method, data in case["results"].items():
            print(f"{case['workload']:<17} {case['chunk_bytes']:6} {case['input_events']:6} "
                  f"{case['output_events']:6} {method:<10} {data['wall_ms']:9.3f} "
                  f"{data['cpu_ms']:9.3f} {data['mib_per_s']:10.2f} "
                  f"{data['speed_vs_reference']:6.2f}x")
    if "latency" in report:
        print("\nSynthetic arrivals plus measured Python service, no network. Milliseconds.")
        print(f"{'schedule':<12} {'window':>7} {'release':>9} {'online':>9} "
              f"{'buffered':>9} {'reference':>10} {'end':>9}")
        for name, case in report["latency"]["cases"].items():
            method = case["methods"]
            print(f"{name:<12} {case['window']:7} {case['window_release_ms']:9.3f} "
                  f"{method['stream_sse']['first_ms']:9.3f} "
                  f"{method['buffered_sse']['first_ms']:9.3f} "
                  f"{method['stream_reference']['first_ms']:10.3f} "
                  f"{method['stream_sse']['completion_ms']:9.3f}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--events", type=int, default=2048, help="nominal size per throughput case")
    cli.add_argument("--repeats", type=int, default=7)
    cli.add_argument("--no-latency", action="store_true", help="omit the synthetic schedule model")
    cli.add_argument("--json", action="store_true", help="include per-case ranges and all controls")
    native.options(cli)
    args = cli.parse_args()
    if args.events < 1 or args.repeats < 1:
        cli.error("events and repeats must be positive")
    start = perf_counter_ns()
    with native.optional(args) as compiled:
        setup = perf_counter_ns() - start
        report = benchmark(args.events, args.repeats, compiled=compiled,
                           latency_cases=not args.no_latency)
        if compiled is not None:
            report["native_setup_ms"] = round(setup/1e6, 3)
            report["native_setup_mode"] = "compile and load" if args.native else "load"
    if args.json:
        print(json.dumps(report, indent=2, allow_nan=False))
    else:
        display(report)


if __name__ == "__main__":
    main()
