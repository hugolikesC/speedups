"""Reproducible offline comparisons for single-batch dispatch (Python 3.10+)."""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import platform
from statistics import median
from time import perf_counter_ns

if __package__:
    from .dispatch import Job, Operation, Scope, _Coordinator, dispatch
    from . import mockbench
    from .mockbench import cpu
else:
    from dispatch import Job, Operation, Scope, _Coordinator, dispatch
    import mockbench
    from mockbench import cpu


METHODS = ("loop", "pool", "keys-loop", "keys-pool", "keys-prio", "plain", "reuse-1", "reuse",
           "priority")
DIRECT = frozenset(METHODS[:5])
FULL = frozenset(("loop", "pool", "plain"))


def workloads():
    batches = mockbench.workloads()
    # Construct distinct instances for every logical request.
    batches["hot"] = tuple(mockbench.Request(r.tool, r.key)
                            for _ in range(4) for r in batches["repeated"])
    batches["cpu"] = cpu.requests()
    batches["tiny"] = tuple(mockbench.Request("lookup", i) for i in range(64))
    return {name: requests for name, requests in batches.items() if requests}


def reference(method, requests, runner, workers, estimates):
    """A direct loop, a direct pool, or a request-specific dictionary shortcut."""
    grouped = method.startswith("keys-")
    unique = tuple(dict.fromkeys(requests)) if grouped else requests
    if method == "keys-prio" and estimates:
        unique = tuple(sorted(unique, key=mockbench.latency_ms, reverse=True))
    if method.endswith(("pool", "prio")):
        answers = mockbench.parallel(unique, runner, workers)
    else:
        answers = mockbench.sequential(unique, runner)
    if grouped:
        table = dict(zip(unique, answers))
        answers = (table[r] for r in requests)
    return tuple(r.value for r in answers), len(unique)


def scheduler_input(requests, runner, estimates):
    functions = {
        name: Operation(lambda args, name=name:
                        runner.call(mockbench.Request(name, args["key"])).value,
                        pure=True)
        for name in {r.tool for r in requests}
    }
    jobs = [Job(str(i), r.tool, {"key": r.key},
                cost=mockbench.latency_ms(r) if estimates else 1)
            for i, r in enumerate(requests)]
    return jobs, functions


def scheduled(method, requests, runner, workers, estimates):
    jobs, functions = scheduler_input(requests, runner, estimates)
    batch = dispatch(jobs, functions, workers=1 if method == "reuse-1" else workers,
                     deduplicate=method != "plain", prioritize=method == "priority")
    if batch.skipped or any(not r.ok or r.id != str(i) for i, r in enumerate(batch.results)):
        raise AssertionError("incorrect completion or order")
    return tuple(r.value for r in batch.results), batch.executed


def trial(name, requests, method, expected, workers, scale):
    runner = cpu if name == "cpu" else mockbench.MockTools(0 if name == "tiny" else scale)
    start = perf_counter_ns()
    if method in DIRECT:
        answer, count = reference(method, requests, runner, workers, name not in ("cpu", "tiny"))
    else:
        answer, count = scheduled(method, requests, runner, workers, name not in ("cpu", "tiny"))
    elapsed = perf_counter_ns() - start
    want = len(requests) if method in FULL else len(set(requests))
    if answer != expected or count != want:
        raise AssertionError(f"bad values or counts for {name} {method}")
    if name != "cpu":
        stats = runner.stats()
        if stats.calls != count or stats.peak_active > workers:
            raise AssertionError("inconsistent mock counters")
    return elapsed / 1_000_000


def run(*, repeat=3, workers=4, scale=1.0, cases=()):
    if (type(repeat) is not int or repeat < 1 or type(workers) is not int or workers < 1
            or type(scale) not in (float, int) or not math.isfinite(scale) or scale < 0):
        raise ValueError("positive repeat/workers and a nonnegative finite scale required")
    samples = {}
    batches = workloads()
    names = (cases,) if isinstance(cases, str) else tuple(cases or batches)
    if any(name not in batches for name in names):
        raise ValueError("thread cases must be drawn from " + ", ".join(batches))
    for name in names:
        requests = batches[name]
        expected = (tuple(cpu.call(r).value for r in requests) if name == "cpu" else
                    tuple(r.value for r in mockbench.expected(requests)))
        rows = {method: [] for method in METHODS}
        # Rotate order so the same implementation does not always run first.
        for i in range(repeat):
            cut = 4*i % len(METHODS)
            for method in METHODS[cut:] + METHODS[:cut]:
                rows[method].append(trial(name, requests, method, expected, workers, scale))
        samples[name] = {
            "logical": len(requests), "unique": len(set(requests)),
            "ms": {method: median(times) for method, times in rows.items()},
            "samples_ms": rows,
        }
    return {"python": platform.python_version(), "workers": workers, "repeat": repeat,
            "delay_scale": scale, "cases": samples}


def setup(*, repeat, workers, cases):
    """Time validation, snapshots, exact keys and ready-queue construction."""
    if type(repeat) is not int or repeat < 1 or type(workers) is not int or workers < 1:
        raise ValueError("positive repeat and workers required")
    batches = workloads()
    names = tuple(cases or batches)
    if any(name not in batches for name in names):
        raise ValueError("setup cases must be drawn from " + ", ".join(batches))
    data = {}
    for name in names:
        requests = batches[name]
        runner = mockbench.MockTools(0)
        jobs, registry = scheduler_input(requests, runner, name not in ("cpu", "tiny"))
        scope = Scope()
        times = []
        for _ in range(repeat):
            start = perf_counter_ns()
            state = _Coordinator(jobs, registry, workers, scope, True, False, False)
            elapsed = perf_counter_ns() - start
            if state.executed or state.frontier.available != len(jobs):
                raise AssertionError("setup must leave all independent jobs pending")
            if len(set(state.keys)) != len(set(requests)):
                raise AssertionError("wrong number of distinct static keys")
            times.append(elapsed / 1_000_000)
            del state
        if runner.stats().calls:
            raise AssertionError("a function was called during setup")
        data[name] = {"logical": len(requests), "ms": median(times), "samples_ms": times}
    return {"python": platform.python_version(), "workers": workers, "repeat": repeat,
            "cases": data}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--scale", type=float, default=1.0, help="multiplier for mock waits")
    parser.add_argument("--case", action="append", choices=tuple(workloads()) + ("empty",),
                        default=[], help="CPU is thread-only and empty is asyncio-only")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--asyncio", action="store_true", help="compare coroutine scheduling")
    mode.add_argument("--setup", action="store_true", help="time only coordinator preparation")
    parser.add_argument("--json", action="store_true", help="emit medians and raw samples")
    options = parser.parse_args()
    try:
        config = dict(repeat=options.repeat, workers=options.workers, scale=options.scale,
                      cases=options.case)
        if options.setup:
            report = setup(repeat=options.repeat, workers=options.workers, cases=options.case)
        elif options.asyncio:
            if __package__:
                from .mockbench import async_bench
            else:
                from mockbench import async_bench
            report = asyncio.run(async_bench.run(**config))
        else:
            report = run(**config)
    except ValueError as exc:
        parser.error(str(exc))
    if options.json:
        print(json.dumps(report, indent=2))
        return
    if options.setup:
        print("Coordinator setup only, median ms with input order and no executions")
        for name, row in report["cases"].items():
            print(f"{name:<10}{row['logical']:>4} jobs {row['ms']:9.3f} ms")
        return
    if options.asyncio:
        async_bench.print_report(report)
        return
    print(f"Python {report['python']}   workers {options.workers}   "
          f"trials {options.repeat}   delay scale {options.scale:g}")
    print("Median milliseconds per batch. Last two columns compare priority against loop and pool.")
    print(f"{'case':<10}{'jobs':>5}{'keys':>5}" + "".join(f"{m:>11}" for m in METHODS) +
          f"{'vs-loop':>10}{'vs-pool':>10}")
    for name, result in report["cases"].items():
        ms = result["ms"]
        print(f"{name:<10}{result['logical']:>5}{result['unique']:>5}" +
              "".join(f"{ms[m]:11.3f}" for m in METHODS) +
              f"{ms['loop']/ms['priority']:9.2f}x{ms['pool']/ms['priority']:9.2f}x")


if __name__ == "__main__":
    main()
