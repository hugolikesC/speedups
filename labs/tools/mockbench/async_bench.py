"""Compare local asyncio scheduling paths with bounded, simulated waits."""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import platform
from statistics import median
from time import perf_counter_ns

from . import Request, _result, expected, latency_ms, workloads as delayed_workloads

if "." in __package__:
    from ..dispatch import Job, Operation, dispatch_async
else:
    from dispatch import Job, Operation, dispatch_async

METHODS = ("loop", "gather", "keys-gather", "priority")


def workloads():
    batches = delayed_workloads()
    batches["hot"] = tuple(Request(r.tool, r.key)
                           for _ in range(4) for r in batches["repeated"])
    batches["tiny"] = tuple(Request("lookup", i) for i in range(64))
    return batches


class _Local:
    """Counters are mutated synchronously on the single event-loop thread."""

    def __init__(self, scale):
        self.scale = scale
        self.active = self.peak = self.calls = 0

    async def call(self, request):
        self.calls += 1
        self.active += 1
        self.peak = max(self.peak, self.active)
        try:
            if self.scale:
                await asyncio.sleep(self.scale * latency_ms(request) / 1000)
            return _result(request).value
        finally:
            self.active -= 1


async def _gather(requests, runner, workers, keyed):
    semaphore = asyncio.Semaphore(workers)

    async def bounded(request):
        async with semaphore:
            return await runner.call(request)

    items = tuple(dict.fromkeys(requests)) if keyed else requests
    answers = await asyncio.gather(*(bounded(r) for r in items))
    if keyed:
        # A specialized oracle for independent requests of this exact type.
        table = dict(zip(items, answers))
        return tuple(table[r] for r in requests)
    return tuple(answers)


async def _schedule(requests, runner, workers):
    registry = {}
    for name in {r.tool for r in requests}:
        async def handler(args, name=name):
            return await runner.call(Request(name, args["key"]))

        registry[name] = Operation(handler, pure=True)
    jobs = [Job(str(i), r.tool, {"key": r.key}, cost=latency_ms(r) if runner.scale else 1)
            for i, r in enumerate(requests)]
    return await dispatch_async(jobs, registry, workers=workers,
                                prioritize=True, deduplicate=True)


async def _trial(method, requests, reference, workers, scale):
    runner = _Local(scale)
    want = len(requests) if method in ("loop", "gather") else len(set(requests))
    start = perf_counter_ns()
    if method == "loop":
        answers = tuple([await runner.call(r) for r in requests])
    elif method == "priority":
        batch = await _schedule(requests, runner, workers)
        answers = tuple(r.value for r in batch.results)
    else:
        answers = await _gather(requests, runner, workers, method == "keys-gather")
    elapsed = perf_counter_ns() - start

    if method == "priority":
        if any(not r.ok or r.id != str(i) for i, r in enumerate(batch.results)):
            raise AssertionError("incorrect completion or order")
        if (batch.executed, batch.reused, batch.skipped) != (want, len(requests)-want, 0):
            raise AssertionError("incorrect dispatch accounting")
    if answers != reference or runner.calls != want:
        raise AssertionError(f"incorrect ordered values or invocation count for {method}")
    limit = 1 if method == "loop" else workers
    if runner.active or not int(bool(requests)) <= runner.peak <= min(limit, want):
        raise AssertionError(f"incorrect concurrency for {method}")
    return elapsed / 1_000_000


async def run(*, repeat=3, workers=4, scale=1.0, cases=()) -> dict:
    """Time complete batches in the caller's loop. Tiny calls always skip sleeps."""
    if (type(repeat) is not int or repeat < 1 or type(workers) is not int or workers < 1
            or type(scale) not in (int, float) or not math.isfinite(scale) or scale < 0):
        raise ValueError("positive repeat/workers and a nonnegative finite scale required")
    batches = workloads()
    names = (cases,) if isinstance(cases, str) else tuple(cases or batches)
    if any(name not in batches for name in names):
        raise ValueError("async cases must be drawn from " + ", ".join(batches))
    data = {}
    for name in names:
        requests = batches[name]
        reference = tuple(r.value for r in expected(requests))
        rows = {method: [] for method in METHODS}
        for i in range(repeat):
            cut = i % len(METHODS)
            for method in METHODS[cut:] + METHODS[:cut]:
                value = await _trial(method, requests, reference, workers,
                                     0 if name == "tiny" else scale)
                rows[method].append(value)
        data[name] = {"logical": len(requests), "unique": len(set(requests)),
                      "ms": {m: median(times) for m, times in rows.items()},
                      "samples_ms": rows}
    return {"python": platform.python_version(), "workers": workers, "repeat": repeat,
            "delay_scale": scale, "cases": data}


def print_report(report):
    print(f"Asyncio   Python {report['python']}   workers {report['workers']}   "
          f"trials {report['repeat']}   delay scale {report['delay_scale']:g}")
    print("Median milliseconds per batch. Both gather baselines use a semaphore.")
    print(f"{'case':<10}{'jobs':>5}{'keys':>5}" + "".join(f"{m:>13}" for m in METHODS))
    for name, row in report["cases"].items():
        print(f"{name:<10}{row['logical']:>5}{row['unique']:>5}" +
              "".join(f"{row['ms'][m]:13.3f}" for m in METHODS))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--case", action="append", choices=tuple(workloads()), default=[])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        report = asyncio.run(run(repeat=args.repeat, workers=args.workers,
                                 scale=args.scale, cases=args.case))
    except ValueError as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_report(report)
