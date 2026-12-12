"""Measure simultaneous and successive reads of immutable SQLite sales summaries."""
import argparse
import asyncio
import json
import random
import sqlite3
import sys
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing
from pathlib import Path
from queue import SimpleQueue
from statistics import median
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from speedups import SingleFlight

WORKERS = 2
MODES = ("pool", "submit", "group", "bulk", "join", "batch", "memo", "ttl")
# Duplicate positions per wave, split by large and small sites.
SCENARIOS = {"unique": (0, 0), "apart": (0, 0),
             **{f"H{4 * h}": (h, 6 - h) for h in range(7)}, "both": (6, 6)}
SQL = "SELECT count(*), sum(units), sum(units*cents) FROM sale WHERE site=?"


def waves(pattern):
    """Each wave has the same eight large and eight small request positions."""
    rng = random.Random(731)
    result = []
    for w in range(4):
        keys = []
        for i in range(8):
            for parity, repeats in enumerate(SCENARIOS[pattern]):
                # Merge positions in two groups of four. Rotating their
                # labels gives every site four appearances across the trial.
                group, index = divmod(i, 4)
                extra = max(0, min(3, repeats - 3 * group))
                site = 4 * group + (w + max(0, index - extra)) % 4
                if pattern == "unique":
                    site = 8 * w + i
                keys.append(2 * site + parity)
        rng.shuffle(keys)
        result.append(tuple(keys))
    return tuple(result)


def expected(key, large):
    # Four consecutive receipts cost the same per unit and sell 1+2+3+4 units.
    m = 1 if key % 2 else large // 4
    return 4 * m, 10 * m, 10 * (m * (100 + 3 * key) + m * (m - 1) // 2)


def ledger(stack, large):
    db = stack.enter_context(closing(sqlite3.connect(":memory:")))
    db.execute("CREATE TABLE sale(site INTEGER, receipt INTEGER, units INTEGER, "
               "cents INTEGER, PRIMARY KEY(site, receipt)) WITHOUT ROWID")
    db.executemany("INSERT INTO sale VALUES (?,?,?,?)", (
        (k, i, 1 + i % 4, 100 + 3 * k + i // 4)
        for k in range(96) for i in range(4 if k % 2 else large)))
    db.commit()

    # One private immutable snapshot and one audit log per worker.
    available, local, logs = SimpleQueue(), threading.local(), []
    for _ in range(WORKERS):
        c = stack.enter_context(closing(sqlite3.connect(":memory:", check_same_thread=False)))
        db.backup(c)
        c.execute("PRAGMA query_only=ON")
        logs.append([])
        available.put((c, logs[-1]))

    def bind():
        local.db, local.log = available.get_nowait()

    def read(key):
        row = local.db.execute(SQL, (key,)).fetchone()
        local.log.append(key)
        return row

    workers = stack.enter_context(ThreadPoolExecutor(max_workers=WORKERS, initializer=bind))
    # A rendezvous starts all threads and prepares the same statement on each.
    ready = threading.Barrier(WORKERS, timeout=15)

    def warm():
        read(64)
        ready.wait()

    for future in [workers.submit(warm) for _ in range(WORKERS)]:
        future.result()
    return workers, read, logs


async def execute(mode, batches, workers, read):
    loop = asyncio.get_running_loop()

    async def load(key):
        return await loop.run_in_executor(workers, read, key)

    async def dispatch(keys):
        if mode in ("submit", "bulk"):
            return await asyncio.gather(*(loop.run_in_executor(workers, read, k) for k in keys))
        values = [None] * len(keys)
        queue = iter(enumerate(keys))

        async def worker():
            for i, key in queue:
                values[i] = await load(key)

        if keys:
            await asyncio.gather(*(worker() for _ in range(min(WORKERS, len(keys)))))
        return values

    output, stats = [], None
    if mode in ("join", "batch", "ttl"):
        async with SingleFlight(load, concurrency=WORKERS, ttl=60 if mode == "ttl" else 0,
                                max_entries=96) as pool:
            for wave in batches:
                if mode == "join":
                    output.extend(await asyncio.gather(*(pool.get(k) for k in wave)))
                else:
                    output.extend(await pool.get_many(wave))
            stats = pool.stats
    else:
        table = {}
        for wave in batches:
            if mode in ("pool", "submit"):
                output.extend(await dispatch(wave))
                continue
            if mode != "memo":
                table = {}
            fresh = [k for k in dict.fromkeys(wave) if k not in table]
            answers = await dispatch(fresh)
            table.update(zip(fresh, answers))
            output.extend(table[k] for k in wave)
    return output, stats


def work(batches):
    all_keys = [k for wave in batches for k in wave]
    each = [k for wave in batches for k in dict.fromkeys(wave)]
    once = list(dict.fromkeys(all_keys))
    return all_keys, each, once


async def trial(mode, batches, env, large):
    workers, read, logs = env
    for log in logs:
        log.clear()
    t = perf_counter_ns()
    result, stats = await execute(mode, batches, workers, read)
    us = (perf_counter_ns() - t) / 1000

    full, each, once = work(batches)
    physical = full if mode in ("pool", "submit") else once if mode in ("memo", "ttl") else each
    if result != [expected(k, large) for k in full]:
        raise AssertionError((mode, "ordered answers"))
    if Counter(k for log in logs for k in log) != Counter(physical):
        raise AssertionError((mode, "actual SQL calls"))
    repeated, later = len(full) - len(each), len(each) - len(once)
    if stats is not None:
        observed = (stats.started, stats.joined, stats.batch_duplicates, stats.hits,
                    stats.failures, stats.active, stats.cached)
        target = (len(physical), repeated if mode == "join" else 0,
                  repeated if mode != "join" else 0, later if mode == "ttl" else 0,
                  0, 0, len(once) if mode == "ttl" else 0)
        if observed != target:
            raise AssertionError((mode, observed, target))
    return round(us, 3)


def lanes(batches, price):
    """Greedy two-worker estimate based on observed saturated throughput."""
    total = 0
    for wave in batches:
        a = b = 0
        for k in wave:
            if a > b:
                a, b = b, a
            a += 2 * price[k % 2]
        total += max(a, b)
    return total


def paired(baseline, values):
    return [a - b for a, b in zip(baseline, values)]


async def measure(repeat, large):
    if repeat < 1 or large < 4 or large % 4:
        raise ValueError("use positive trials and a positive multiple of four rows")
    rng = random.Random(1943)
    with ExitStack() as stack:
        start = perf_counter_ns()
        env = ledger(stack, large)
        setup = (perf_counter_ns() - start) / 1e6

        async def samples(experiments):
            times = {name: {m: [] for m in modes} for name, (_, modes) in experiments.items()}
            order = list(experiments)
            for r in range(repeat + 1):
                rng.shuffle(order)
                for name in order:
                    batches, methods = experiments[name]
                    for m in rng.sample(methods, len(methods)):
                        elapsed = await trial(m, batches, env, large)
                        if r:
                            times[name][m].append(elapsed)
            return times

        # Sites 64..95 are reserved for calibration and never appear in test runs.
        start = perf_counter_ns()
        pilot = await samples({
            "large": ((tuple(range(64, 96, 2)),) * 4, ("pool",)),
            "small": ((tuple(range(65, 96, 2)),) * 4, ("pool",)),
            "mixed": (tuple(tuple(k + 64 for k in wave) for wave in waves("apart")),
                      ("pool", "join", "batch"))})
        price = [median(pilot[k]["pool"]) / 64 for k in ("large", "small")]
        mixed = pilot["mixed"]
        penalty = {m: median(paired(mixed[m], mixed["pool"])) for m in ("join", "batch")}
        calibration = (perf_counter_ns() - start) / 1e6
        report = {"workers": WORKERS, "rows_per_site": [large, 4], "repeat": repeat,
                  "setup_ms": round(setup, 3), "calibration_ms": round(calibration, 3),
                  "pilot_us": pilot, "price_us": price, "penalty_us": penalty, "cases": {}}
        tests = {name: (waves(name), MODES) for name in SCENARIOS}
        runs = await samples(tests)
        reference = work(waves("apart"))[0]
        for name, (batches, _) in tests.items():
            full, each, once = work(batches)
            loads = [[sum(k % 2 == p for k in keys) for p in (0, 1)]
                     for keys in (full, each, once)]
            if (loads[0] != [32, 32] or loads[1] != [32 - 4 * x for x in SCENARIOS[name]]
                    or any(a % 2 != b % 2 for a, b in zip(full, reference))
                    or (name == "unique" and len(once) != 64)
                    or (name != "unique" and Counter(full) != Counter(reference))):
                raise AssertionError("unmatched request mix")
            saved = sum((a - b) * c for a, b, c in zip(loads[0], loads[1], price))
            critical = lanes(batches, price) - lanes(map(dict.fromkeys, batches), price)
            times = runs[name]
            delta = {m: paired(times["pool"], values) for m, values in times.items()}
            report["cases"][name] = {
                "sql_calls": dict(zip(("all", "per_wave", "retained"), loads)),
                "weighted_net_us": {m: round(saved - penalty[m], 3) for m in penalty},
                "lane_net_us": {m: round(critical - penalty[m], 3) for m in penalty},
                "median_net_us": {m: round(median(ds), 3) for m, ds in delta.items()},
                "wins": {m: sum(d > 0 for d in ds) for m, ds in delta.items()},
                "median_us": {m: median(values) for m, values in times.items()},
                "samples_us": times}
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repeat", type=int, default=7)
    p.add_argument("--rows", type=int, choices=(512, 8192), default=8192,
                   help="receipt count at a large site")
    p.add_argument("--quick", action="store_true", help="one trial with smaller sales sites")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    if args.repeat < 1:
        p.error("repeat must be positive")
    report = asyncio.run(measure(1, 512) if args.quick else measure(args.repeat, args.rows))
    if args.json:
        print(json.dumps(report, indent=2))
        return
    print(f"Setup {report['setup_ms']:.1f} ms, pilot {report['calibration_ms']:.1f} ms.")
    print("Median microseconds per four waves. H counts avoided large reads out of 24.")
    print("case     " + "".join(f"{m:>10}" for m in MODES))
    for name, row in report["cases"].items():
        print(f"{name:<9}" + "".join(f"{row['median_us'][m]:10.1f}" for m in MODES))
    print("Savings vs pool (us): weighted estimate, two lanes, paired median, wins")
    for name, row in report["cases"].items():
        for m in ("join", "batch"):
            print(f"{name:<8} {m:<6} {row['weighted_net_us'][m]:9.1f} "
                  f"{row['lane_net_us'][m]:9.1f} {row['median_net_us'][m]:9.1f} "
                  f"{row['wins'][m]}/{report['repeat']}")


if __name__ == "__main__":
    main()
