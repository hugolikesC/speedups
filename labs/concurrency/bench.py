"""Local dispatch benchmarks. No external service, files, or credentials."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import platform
import statistics
import time
from dataclasses import asdict, dataclass

if __package__:
    from .mock import MockDevice
    from .scheduler import Controller, Job, Pool, Throttled
    from .virtual import simulate
else:
    from mock import MockDevice
    from scheduler import Controller, Job, Pool, Throttled
    from virtual import simulate


WIDTH = 16
CAPACITY = 48
ATTEMPTS = 12
BACKOFF = .002
MAX_BACKOFF = .25


@dataclass(frozen=True)
class Case:
    name: str
    latency: float
    jitter: float
    operations: int | None = None
    units: int | None = None
    window: float = 1.0
    unit_window: float = 1.0
    ceiling: int | None = None


VIRTUAL = (
    Case("latency", .016, .008),
    Case("budgets", .016, .008, operations=10, units=23, window=.0625, unit_window=.078125),
    Case("saturation", .016, .008, ceiling=5),
)
WALL = Case("local-wait", .002, .0005)
OVERHEAD = Case("immediate", 0.0, 0.0)


def workload(n: int):
    """Small immutable inputs shared across policies, with three cost classes."""
    return [
        Job(str(i), f"record-{i}".encode() * 4, (1, 2, 6)[(7*i + i//5) % 3], str(i % 4))
        for i in range(n)
    ]


def strategies(case: Case):
    names = ["serial", "workers16", "fixed16"]
    if case.ceiling is not None:
        names.append("matched5")
    return names + ["adaptive", "ramp"]


async def run_case(case: Case, policy: str, jobs, seed: int, *, virtual: bool, max_attempts: int = ATTEMPTS):
    """Time dispatch through last result. Build fixtures and check outputs outside."""
    loop = asyncio.get_running_loop()
    now = loop.time if virtual else time.perf_counter
    device = None if case == OVERHEAD else MockDevice(
        latency=case.latency, jitter=case.jitter, seed=seed, max_in_flight=case.ceiling,
        operations_limit=case.operations, units_limit=case.units,
        operation_window=case.window, unit_window=case.unit_window,
    )

    async def operation(job):
        if device is None:
            return job.payload
        reply = await device.run(job.key, cost=job.cost, payload=job.payload)
        if reply.status == 429:
            raise Throttled(reply.retry_after)
        if reply.status != 200:
            raise RuntimeError(f"unexpected device status {reply.status}")
        return reply.result

    done = []
    attempts = 0
    resource_limit = None
    begin = now()
    if policy in ("serial", "workers16"):
        # A bounded worker pool, without creating one task per input.
        # Each worker backs off independently on explicit throttling.
        source = iter(jobs)

        async def worker():
            nonlocal attempts
            for job in source:
                for i in range(max_attempts):
                    attempts += 1
                    try:
                        result = await operation(job)
                    except Throttled as exc:
                        if i + 1 == max_attempts:
                            done.append((job.key, None, now() - begin))
                            break
                        delay = min(MAX_BACKOFF, BACKOFF * 2**i)
                        await asyncio.sleep(max(delay, exc.retry_after or 0))
                    else:
                        done.append((job.key, result, now() - begin))
                        break

        if policy == "serial":
            await worker()
        else:
            await asyncio.gather(*(worker() for _ in range(WIDTH)))
    else:
        adaptive = policy in ("adaptive", "ramp")
        initial = 4 if adaptive else case.ceiling if policy == "matched5" else WIDTH
        gate = Controller(case.operations, case.units, initial=initial, maximum=WIDTH,
                          window=case.window, unit_window=case.unit_window,
                          adaptive=adaptive, clock=loop.time, slow_start=policy == "ramp")
        async with Pool(operation, gate, capacity=CAPACITY, max_attempts=max_attempts,
                        retry_delay=BACKOFF, retry_cap=MAX_BACKOFF) as pool:
            async for row in pool.results(jobs):
                if row.error is not None and not isinstance(row.error, Throttled):
                    raise row.error
                done.append((row.job.key, row.value, now() - begin))
        attempts = pool.stats.attempts
        resource_limit = gate.limit
    elapsed = now() - begin

    if len(done) != len(jobs) or len({key for key, _, _ in done}) != len(jobs):
        raise AssertionError("missing or duplicate result")
    expected = {
        job.key: job.payload if device is None else hashlib.sha256(job.payload).digest()
        for job in jobs
    }
    for key, value, _ in done:
        if key not in expected or (value is not None and value != expected[key]):
            raise AssertionError("result differs from direct computation")
    if device is not None:
        if device.in_flight or attempts != sum(device.attempts.values()):
            raise AssertionError("unaccounted attempt")
    successes = sorted(t for _, v, t in done if v is not None)
    if device is not None and len(successes) != device.succeeded:
        raise AssertionError("success counts disagree")
    return {
        "scenario": case.name, "policy": policy, "jobs": len(jobs),
        "successful": len(successes), "attempts": attempts,
        "throttled": attempts - len(successes),
        "device_peak": None if device is None else device.peak_in_flight,
        "final_limit": resource_limit, "seconds": elapsed,
        "successful_per_second": len(successes) / elapsed if elapsed else None,
        "p95_batch_finish_seconds": (
            successes[math.ceil(.95 * len(successes)) - 1] if successes else None
        ),
    }


def compare(case: Case, n: int, seed: int, repeats: int, virtual: bool, max_attempts=ATTEMPTS):
    jobs = workload(n)
    names = strategies(case)
    records = {name: [] for name in names}
    # Rotate order between real-time repeats so one policy is not always last.
    for i in range(1 if virtual else repeats):
        split = i % len(names)
        for name in names[split:] + names[:split]:
            work = run_case(case, name, jobs, seed, virtual=virtual, max_attempts=max_attempts)
            result = simulate(work) if virtual else asyncio.run(work)
            records[name].append(result)
    rows = []
    for name in names:
        runs = records[name]
        durations = [run["seconds"] for run in runs]
        elapsed = statistics.median(durations)
        row = dict(min(runs, key=lambda r: abs(r["seconds"] - elapsed)))
        if any(r["successful"] != row["successful"] for r in runs):
            raise AssertionError("real-time repeats have differing success counts")
        row["seconds"] = elapsed
        row["successful_per_second"] = row["successful"] / elapsed if elapsed else None
        row["seconds_samples"] = durations
        p95s = [r["p95_batch_finish_seconds"] for r in runs]
        row["p95_batch_finish_samples"] = p95s
        row["p95_batch_finish_seconds"] = statistics.median(p95s) if row["successful"] else None
        row["time_basis"] = "virtual" if virtual else "wall"
        row["serial_ratio"] = (
            (rows[0]["seconds"] if rows else elapsed) / elapsed
            if elapsed and row["successful"] == n and (not rows or rows[0]["successful"] == n)
            else None
        )
        rows.append(row)
    return rows


def print_report(rows):
    print("Relative speed uses serial time divided by elapsed time, only for complete runs.")
    print("Time     Workload     Policy       Done/Jobs    Time ms     Jobs/s  Relative"
          "   Busy  Peak   p95 ms")
    for r in rows:
        speed = "-" if r["serial_ratio"] is None else f'{r["serial_ratio"]:.2f}x'
        peak = r["device_peak"] if r["device_peak"] is not None else "-"
        p95 = r["p95_batch_finish_seconds"]
        finish = "-" if p95 is None else f"{p95*1000:.2f}"
        rate = r["successful_per_second"]
        throughput = "-" if rate is None else f"{rate:.1f}"
        complete = f'{r["successful"]}/{r["jobs"]}'
        print(f'{r["time_basis"]:<8} {r["scenario"]:<12} {r["policy"]:<11} '
              f'{complete:>10} {r["seconds"] * 1000:>10.2f} {throughput:>10} {speed:>9} '
              f'{r["throttled"]:>6} {peak:>5} {finish:>8}')
    print("Busy counts throttled attempts. Peak counts actual concurrent device operations.")
    print("p95 measures elapsed time from batch start to the 95th percentile of successes.")
    print("Virtual time skips waits and excludes scheduling costs. Wall time includes them.")


def positive(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("all", "virtual", "wall", "overhead", "lookup"),
                        default="all", help="all covers dispatch scenarios. lookup is separate")
    parser.add_argument("--jobs", type=positive, default=96)
    parser.add_argument("--repeats", type=positive, default=5, help="wall-time repetitions")
    parser.add_argument("--max-attempts", type=positive, default=ATTEMPTS)
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--json", action="store_true", help="include raw wall-time samples")
    args = parser.parse_args()
    if args.mode == "lookup":
        if __package__:
            from .lookup_bench import run_lookup
        else:
            from lookup_bench import run_lookup
        data = run_lookup(seed=args.seed, repeats=args.repeats)
        if args.json:
            print(json.dumps(data, indent=2, allow_nan=False))
        else:
            print("Rolling unit ledger maintenance and lookups, elapsed wall time")
            print("Workload   Method       Inserts  Refunds  Queries  Blocked     Time ms    Ratio")
            for r in data["results"]:
                print(f'{r["scenario"]:<10} {r["policy"]:<11} {r["admissions"]:>8} '
                      f'{r["refunds"]:>8} {r["queries"]:>8} {r["blocked"]:>8} '
                      f'{r["seconds"] * 1000:>11.3f} {r["fastest_reference_ratio"]:>7.2f}x')
            print("Ratio uses the faster reference median divided by this method's median.")
        return
    cases = []
    if args.mode in ("all", "virtual"):
        cases.extend(VIRTUAL)
    if args.mode in ("all", "wall"):
        cases.append(WALL)
    if args.mode in ("all", "overhead"):
        cases.append(OVERHEAD)
    rows = []
    for case in cases:
        rows.extend(compare(case, args.jobs, args.seed, args.repeats, case in VIRTUAL, args.max_attempts))
    if args.json:
        print(json.dumps({
            "python": platform.python_version(), "seed": args.seed, "max_attempts": args.max_attempts,
            "workloads": [asdict(c) for c in cases], "results": rows,
        }, indent=2, allow_nan=False))
    else:
        print_report(rows)


if __name__ == "__main__":
    main()
