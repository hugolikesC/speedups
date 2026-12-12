"""Time to the first usable aggregate on a synthetic, scheduled live feed.

Run with python3 -B latency.py or use benchmark() for JSON-friendly results.
The first result is the mean duration of the first W validated measurements.
All methods then finish the same feed and check all per-sensor aggregates.

Release times are inputs to a model. Local parser and consumer work is timed
with perf_counter_ns, including stalls and instrumentation. A single reader
starts a packet at max(release time, previous finish). There is no sleep or
I/O. Buffered readers get a free preassembled body at the last release.
Scheduling can hide measured work, but never reduces its service time.
"""
from __future__ import annotations

import argparse
import json
from statistics import median
from time import perf_counter_ns as clock
from typing import NamedTuple

if __package__:
    from .consumer import FeedConsumer, Metric, Summary
    from .fixtures import frames, metric_records, scheduled_chunks
    from .reference import ReferenceParser
    from .sse import SSEParser
else:
    from consumer import FeedConsumer, Metric, Summary
    from fixtures import frames, metric_records, scheduled_chunks
    from reference import ReferenceParser
    from sse import SSEParser


class _FixtureLF:
    """Fast control for the fixtures' one-data-line LF subset only."""

    def __init__(self, consumer):
        self.accept = consumer.accept_json
        self.tail = b""

    def feed(self, chunk):
        raw = self.tail + chunk
        start = 0
        while True:
            stop = raw.find(b"\n\n", start)
            if stop < 0:
                self.tail = raw[start:]
                return
            kind = "message"
            if raw.startswith(b"event: ", start):
                end_name = raw.index(b"\n", start, stop)
                kind = raw[start+7:end_name].decode()
                start = end_name + 1
            if not raw.startswith(b"data: ", start):
                raise ValueError("unsupported LF fixture")
            yield self.accept(raw[start+6:stop].decode(), kind)
            start = stop + 2

    def finish(self):
        if self.tail:
            raise ValueError("incomplete LF fixture")


class _Run(NamedTuple):
    first: int
    completion: int
    service: int
    mean: float
    summary: Summary


def _run(engine, packets, window):
    started = clock()
    consumer = FeedConsumer()
    if engine == "lf":
        parser = _FixtureLF(consumer)
        feed = parser.feed
    else:
        if engine == "sse":
            parser = SSEParser()
            parse = parser.iter_feed
        else:
            parser = ReferenceParser()
            parse = parser.feed
        accept = consumer.accept

        def feed(data):
            return map(accept, parse(data))

    first = mean = None
    count = total = 0
    now = service = clock() - started
    for release, chunk in packets:
        begin = max(now, release)
        tick = clock()
        for update in feed(chunk):
            if update.kind != "metric" or update.seq != count or update.data["unit"] != "ms":
                raise ValueError("unexpected metric sequence or unit")
            total += update.data["value"]
            count += 1
            if count == window:
                mean = total / window
                first = begin + (clock() - tick)
        elapsed = clock() - tick
        now = begin + elapsed
        service += elapsed

    tick = clock()
    if parser.finish():
        raise ValueError("unexpected events at EOF")
    summary = consumer.finish()
    elapsed = clock() - tick
    if first is None:
        raise ValueError("window not reached")
    return _Run(first, now + elapsed, service + elapsed, mean, summary)


def _expected(records):
    # Independent oracle outside the timed section.
    values = {}
    for r in records:
        values.setdefault((r["sensor"], r["unit"]), []).append(r["value"])
    metrics = {k: Metric(len(a), sum(a), min(a), max(a)) for k, a in values.items()}
    channels = {k[0]: v[0] for k, v in metrics.items()}
    return Summary(len(records), 0, channels, metrics, ())


def _case(packets, wire, records, expected, window, floor, repeats):
    last = packets[-1][0]
    buffered = ((last, wire),)
    mean = sum(r["value"] for r in records[:window]) / window
    methods = [
        ("buffered_lf", "lf", buffered),
        ("buffered_sse", "sse", buffered),
        ("stream_lf", "lf", packets),
        ("stream_reference", "reference", packets),
        ("stream_sse", "sse", packets),
    ]
    samples = {label: [] for label, _, _ in methods}
    # Warm up each method once. Rotate execution order across measured rounds.
    for trial in range(repeats + 1):
        for label, engine, schedule in methods:
            run = _run(engine, schedule, window)
            if run.mean != mean or run.summary != expected:
                raise RuntimeError(f"{label} disagrees with aggregate oracle")
            earliest = last if label.startswith("buffered_") else floor
            if not (earliest <= run.first <= run.completion and
                    max(last, run.service) <= run.completion <= last + run.service):
                raise RuntimeError(f"{label} violates schedule causality")
            if trial:
                samples[label].append(run[:3])
        methods.append(methods.pop(0))

    def ms(values):
        return round(median(values) / 1_000_000, 6)

    timings = {}
    for label, runs in samples.items():
        first, completion, service = zip(*runs)
        timings[label] = {"first_ms": ms(first), "completion_ms": ms(completion),
                          "service_ms": ms(service)}
    return {"window": window, "mean_ms": mean, "packets": len(packets),
            "window_release_ms": floor / 1_000_000,
            "final_release_ms": last / 1_000_000, "methods": timings}


def benchmark(count: int = 128, window: int = 8, interval_us: int = 1000,
              batch_size: int = 4, chunk_size: int = 256, repeats: int = 9,
              named: bool = True) -> dict:
    """Return medians over repeated local replays and the assumed schedule."""
    if not 1 <= window <= count or repeats < 1:
        raise ValueError("require 1 <= window <= count and positive repeats")
    if interval_us < 0 or batch_size < 1 or chunk_size < 1:
        raise ValueError("require nonnegative interval and positive sizes")
    records = tuple(metric_records(count))
    events = tuple(frames(records, named=named))
    wire = b"".join(events)
    expected = _expected(records)
    gap = interval_us * 1000
    paced = tuple(scheduled_chunks(events, interval_ns=gap,
                                   batch_size=batch_size, chunk_size=chunk_size))
    # First possible arrival of all bytes needed for the requested mean.
    batch_end = ((window + batch_size - 1) // batch_size) * batch_size
    floor = (min(count, batch_end) - 1) * gap
    if b"".join(chunk for _, chunk in paced) != wire:
        raise RuntimeError("packetizer changed bytes")
    return {
        "model": "scheduled releases plus measured serial processing, no network",
        "statistic": "median after one excluded warmup per method and case",
        "config": {"count": count, "window": window, "interval_us": interval_us,
                   "batch_size": batch_size, "chunk_size": chunk_size, "repeats": repeats,
                   "named": named, "wire_bytes": len(wire)},
        "cases": {
            "available": _case(((0, wire),), wire, records, expected, window, 0, repeats),
            "paced": _case(paced, wire, records, expected, window, floor, repeats),
            "needs_all": _case(paced, wire, records, expected, count, paced[-1][0], repeats),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=128)
    parser.add_argument("--window", type=int, default=8)
    parser.add_argument("--interval-us", type=int, default=1000)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--chunk-size", type=int, default=256)
    parser.add_argument("--repeats", type=int, default=9)
    parser.add_argument("--data-only", dest="named", action="store_false")
    parser.add_argument("--json", action="store_true")
    options = vars(parser.parse_args())
    as_json = options.pop("json")
    try:
        report = benchmark(**options)
    except ValueError as exc:
        parser.error(str(exc))
    if as_json:
        print(json.dumps(report, indent=2, allow_nan=False))
        return
    print("Synthetic feed. Release times are assumed. Service is measured locally.")
    print("First and completion use the schedule model. LF handles only the fixture format.")
    print(f"Medians of {options['repeats']} measured runs per method. All times in ms.")
    for name, case in report["cases"].items():
        print(f"\n{name}   first {case['window']} samples   mean {case['mean_ms']:.3f} ms"
              f"   released {case['window_release_ms']:.3f}   end {case['final_release_ms']:.3f}")
        print(f"{'method':<20} {'first':>10} {'completion':>12} {'service':>10}")
        for label, row in case["methods"].items():
            print(f"{label:<20} {row['first_ms']:>10.3f}"
                  f" {row['completion_ms']:>12.3f} {row['service_ms']:>10.3f}")


if __name__ == "__main__":
    main()
