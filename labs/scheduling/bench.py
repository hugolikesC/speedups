"""Reproducible local timings, deterministic schedules and recovery counts."""
from __future__ import annotations

import argparse
import json
import platform
from random import Random
from statistics import median
from time import perf_counter_ns, process_time_ns

if __package__:
    from . import dispatch, packing, recovery, test_dispatch
else:
    import dispatch, packing, recovery, test_dispatch


def _measure(methods, call, verify, repeats):
    """Warm once, then rotate the first method. Validate outside timed regions."""
    samples = {name: ([], []) for name in methods}
    for r in range(repeats + 1):
        offset = r % len(methods)
        for name in methods[offset:] + methods[:offset]:
            start = perf_counter_ns()
            cpu = process_time_ns()
            value = call(name)
            ticks = process_time_ns() - cpu
            wall = perf_counter_ns() - start
            verify(name, value)
            if r:
                samples[name][0].append(ticks)
                samples[name][1].append(wall)
            del value
    return {k: {"cpu_ms": median(cpu)/1e6, "wall_ms": median(wall)/1e6}
            for k, (cpu, wall) in samples.items()}


def datasets(n, seed):
    """Include cases where scanning, sorted best fit or simple streaming wins."""
    rng = Random(seed)
    item, caps = packing.Item, packing.Caps
    yield "two_waves", [
        item(i, 350, 640) if i < n//2 else item(i, 640, 350) for i in range(n)
    ], caps(1000, 1000, 2)
    # Size-heavy bins leave ample work, but insufficient room for
    # the second run. Both final runs can fill those earlier gaps.
    blocked = ((100, 950), (850, 100), (700, 50), (150, 700))
    yield "blocked", [
        item(i, *blocked[4*i//n]) for i in range(n)
    ], caps(1000, 1000, 2)
    yield "mixed", [
        item(i, rng.randrange(1, 951), rng.randrange(1, 951)) for i in range(n)
    ], caps(1000, 1000, 16)
    yield "quantized", [
        item(i, 25*rng.randint(1, 36), 25*rng.randint(1, 36)) for i in range(n)
    ], caps(1000, 1000, 12)
    yield "one_axis", [
        item(i, rng.randrange(1, 951), 1) for i in range(n)
    ], caps(1000, 1000, 32)
    yield "count_only", [
        item(i, rng.randint(1, 45), rng.randint(1, 55)) for i in range(n)
    ], caps(1000, 1000, 16)
    # The first-fit worst-case construction, scaled to about n jobs.
    d = 2
    while 2*(d+1)**3 <= n:
        d += 1
    count = 2*d*d
    unit = (d+1)*count
    m = d*(d-1)
    yield "stripes", [item(i, *((unit, 1) if i < m else
                                (1, unit-1) if i < 2*m else (d+1, d+1)))
                      for i in range(count*d)], caps(d*unit, d*unit, count)
    yield "tiny", [
        item(i, rng.randint(1, 100), rng.randint(1, 75)) for i in range(min(n, 48))
    ], caps(100, 75, 5)


def packing_runs(n, seed, repeats):
    methods = ("scan", "sweep", "auto", "balanced", "best", "next")
    result = {}
    for label, jobs, limits in datasets(n, seed):
        expected = packing.pack(jobs, limits, method="scan")
        sizes = {}

        def verify(name, answer):
            packing.validate(jobs, limits, answer)
            if name in ("auto", "sweep", "scan") and answer != expected:
                raise AssertionError(f"changed assignment for {label} with {name}")
            if name == "balanced" and len(answer) > len(expected):
                raise AssertionError("balanced placement worsened the batch count")
            if len(answer) != sizes.setdefault(name, len(answer)):
                raise AssertionError("non-deterministic batch count")

        times = _measure(methods, lambda name: packing.pack(jobs, limits, method=name),
                         verify, repeats)
        for name, metrics in times.items():
            metrics.update(jobs=len(jobs), batches=sizes[name],
                           jobs_per_cpu_s=1000*len(jobs)/metrics["cpu_ms"],
                           scan_ratio=times["scan"]["cpu_ms"]/metrics["cpu_ms"])
        result[label] = times
    return result


def dispatch_runs(repeats):
    schedules = {}
    for label, jobs, limits in test_dispatch.workloads():
        reports = {}

        def verify(name, runs):
            dispatch.validate(jobs, limits, runs)
            reports[name] = dispatch.metrics(runs)

        times = _measure(("fifo", "first", "fit"),
                         lambda name: dispatch.simulate(jobs, limits, name), verify, repeats)
        bound = dispatch.lower_bound_ms(jobs, limits)
        for name, row in reports.items():
            row.update(times[name], lower_bound_ms=bound)
            if row["makespan_ms"] < bound:
                raise AssertionError("invalid timing bound")
        schedules[label] = reports
    return schedules


def _replay(n, selective):
    order = tuple(range(1, n+1))
    sent = 0

    def worker(pending, attempt):
        nonlocal sent
        batch = pending if selective else order
        sent += len(batch)
        divisor = 10**attempt
        for job in reversed(batch):
            if attempt == 3 or job % divisor:
                yield job, job*job

    result = recovery.recover(order, worker, max_attempts=3)
    return result, sent


def recovery_runs(n, repeats):
    expected = {i: i*i for i in range(1, n+1)}
    counts = {}

    def verify(name, answer):
        result, sent = answer
        if result.missing or result.values != expected or list(result.values) != list(expected):
            raise AssertionError("recovery changed output or ID order")
        counts[name] = dict(attempts=result.attempts, jobs=n, submitted_ids=sent,
                            duplicates=result.duplicates)

    times = _measure(("whole", "pending"), lambda name: _replay(n, name == "pending"),
                     verify, repeats)
    return {name: dict(**counts[name], **sample) for name, sample in times.items()}


def run(n=2048, seed=90210, repeats=3, index_jobs=1024):
    if min(n, repeats, index_jobs) < 1:
        raise ValueError("positive jobs, repeats and index-jobs required")
    return dict(python=platform.python_version(), implementation=platform.python_implementation(),
                seed=seed, repeats=repeats, jobs=n,
                packing=packing_runs(n, seed, repeats),
                dispatch=dispatch_runs(repeats),
                dispatch_index=test_dispatch.index_benchmark(index_jobs),
                recovery=recovery_runs(n, repeats))


def show(data):
    print(data["implementation"], data["python"], "jobs", data["jobs"],
          "seed", data["seed"], "measured repetitions", data["repeats"])
    print("\nPacking   (planning times only, includes validation of input jobs)")
    print("case         method    jobs   bins     CPU ms    wall ms  jobs/CPU s   scan/CPU")
    for name, rows in data["packing"].items():
        for method, r in rows.items():
            print(f"{name:12} {method:7} {r['jobs']:6} {r['batches']:6} "
                  f"{r['cpu_ms']:10.3f} {r['wall_ms']:10.3f} {r['jobs_per_cpu_s']:11,.0f} "
                  f"{r['scan_ratio']:9.2f}x")

    print("\nDispatch  (span, lower bound, p95 wait and p99 latency in simulated ms)")
    print("case         policy    jobs    span     LB    p95    p99    jobs/s   planner CPU ms")
    for name, rows in data["dispatch"].items():
        for method, r in rows.items():
            print(f"{name:12} {method:7} {r['jobs']:6} {r['makespan_ms']:7} "
                  f"{r['lower_bound_ms']:6} {r['p95_wait_ms']:6} {r['p99_latency_ms']:6} "
                  f"{r['jobs_per_s']:9.2f} {r['cpu_ms']:16.3f}")
    idx = data["dispatch_index"]
    print(f"Same first-feasible schedule, {idx['jobs']} distinct seat counts, "
          f"{idx['rows_cpu_ns']/1e6:.3f} ms rows vs {idx['blocks_cpu_ns']/1e6:.3f} ms "
          f"blocks, {idx['speedup']:.2f}x")

    print("\nRecovery  (reverse-order integer results, deterministic omissions)")
    for method, r in data["recovery"].items():
        print(f"{method:8} {r['submitted_ids']} submitted IDs, {r['duplicates']} duplicates, "
              f"{r['attempts']} passes, {r['cpu_ms']:.3f} CPU ms")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", type=int, default=2048)
    p.add_argument("--seed", type=int, default=90210)
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--index-jobs", type=int, default=1024)
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    record = run(args.jobs, args.seed, args.repeats, args.index_jobs)
    if args.json:
        print(json.dumps(record, indent=2, allow_nan=False))
    else:
        show(record)
