"""Time equivalent, varying queries. No third-party dependencies or data."""

from __future__ import annotations

import argparse
from bisect import bisect_left
import gc
import json
from math import ceil
import platform
from random import Random
from statistics import median
from time import perf_counter_ns

if __package__:
    from .table import Table
else:
    from table import Table


SCHEMA = {"t": int, "account": int, "region": str, "active": bool, "amount": int}
TASKS = ("lookup", "interval", "band", "totals", "counts", "early")


def fixture(size, count, seed):
    rng = Random(seed)
    regions = [f"region-{i}" for i in range(24)]
    accounts = max(1, size // 8)
    rows = [
        {"t": i // 3, "account": rng.randrange(accounts), "region": rng.choice(regions),
         "active": rng.randrange(4) != 0, "amount": rng.randint(-10000, 10000)}
        for i in range(size)
    ]
    ticks = rows[-1]["t"] + 1
    queries = {task: [] for task in TASKS}
    for i in range(count):
        account = accounts + i if i % 11 == 10 else rng.randrange(accounts)
        queries["lookup"].append((account, rng.randint(-6000, 3000)))
        lo = rng.randrange(ticks)
        queries["interval"].append((lo, min(ticks, lo + rng.randint(16, 50))))
        width = max(1, rng.randint(ticks // 2, (9 * ticks) // 10))
        lo = rng.randrange(ticks - width + 1)
        queries["totals"].append((lo, lo + width))
        queries["early"].append((rng.randint(-9000, -1000),))
    for _ in range(count):
        low = rng.randint(-10000, 9989)
        queries["band"].append((low, low + 12))
    for i, (lo, hi) in enumerate(queries["totals"]):
        a = rng.choice(regions)
        b = a if i % 9 == 0 else rng.choice(regions)
        queries["counts"].append((bool(i % 2), a, b, lo, hi))
    return rows, queries


def _records(acc):
    return [{"key": key, "count": count, "sum": total}
            for key, (count, total) in acc.items()]


class Scan:
    """Hand-written loops with early termination and known sorted times."""

    def __init__(self, rows):
        self.rows = rows

    def lookup(self, query):
        account, minimum = query
        out = []
        for row in self.rows:
            if row["account"] == account and row["active"] and row["amount"] >= minimum:
                out.append({"t": row["t"], "amount": row["amount"]})
                if len(out) == 8:
                    break
        return out

    def interval(self, query):
        start, stop = query
        out = []
        for row in self.rows:
            t = row["t"]
            if t >= stop:
                break
            if t >= start and row["active"]:
                out.append({"account": row["account"], "amount": row["amount"]})
                if len(out) == 12:
                    break
        return out

    def band(self, query):
        low, high = query
        out = []
        for row in self.rows:
            if low <= row["amount"] < high and row["active"]:
                out.append({"t": row["t"], "amount": row["amount"]})
                if len(out) == 8:
                    break
        return out

    def totals(self, query):
        start, stop = query
        acc = {}
        get = acc.get
        for row in self.rows:
            t = row["t"]
            if t >= stop:
                break
            if t < start:
                continue
            key = row["region"]
            pair = get(key)
            if pair is None:
                acc[key] = [1, row["amount"]]
            else:
                pair[0] += 1
                pair[1] += row["amount"]
        return _records(acc)

    def counts(self, query):
        active, a, b, lo, hi = query
        count = 0
        for row in self.rows:
            t = row["t"]
            if t >= hi:
                break
            if t >= lo and row["active"] == active:
                key = row["region"]
                if key != a and key != b:
                    count += 1
        return count

    def early(self, query):
        minimum, = query
        out = []
        for row in self.rows:
            if row["active"] and row["amount"] >= minimum:
                out.append({"t": row["t"], "amount": row["amount"]})
                if len(out) == 8:
                    break
        return out


class Manual(Scan):
    """Hand-tuned postings and matching per-region prefixes, no table copy."""

    def __init__(self, rows):
        super().__init__(rows)
        self.active = {}
        self.ticks = []
        self.regions = {}
        self.amounts = []
        self.by_status = {True: [], False: []}
        self.by_status_region = {True: {}, False: {}}
        for i, row in enumerate(rows):
            t = row["t"]
            self.ticks.append(t)
            if row["active"]:
                self.active.setdefault(row["account"], []).append(row)
                self.amounts.append((row["amount"], i))
            key = row["region"]
            self.by_status[row["active"]].append(t)
            self.by_status_region[row["active"]].setdefault(key, []).append(t)
            group = self.regions.get(key)
            if group is None:
                group = self.regions[key] = ([], [], [0])
            times, positions, prefix = group
            times.append(t)
            positions.append(i)
            prefix.append(prefix[-1] + row["amount"])
        self.amounts.sort()

    def lookup(self, query):
        account, minimum = query
        out = []
        for row in self.active.get(account, ()):
            if row["amount"] >= minimum:
                out.append({"t": row["t"], "amount": row["amount"]})
                if len(out) == 8:
                    break
        return out

    def interval(self, query):
        start, stop = query
        out = []
        for i in range(bisect_left(self.ticks, start), bisect_left(self.ticks, stop)):
            row = self.rows[i]
            if row["active"]:
                out.append({"account": row["account"], "amount": row["amount"]})
                if len(out) == 12:
                    break
        return out

    def band(self, query):
        low, high = query
        lo = bisect_left(self.amounts, (low,))
        hi = bisect_left(self.amounts, (high,), lo)
        positions = sorted(i for _, i in self.amounts[lo:hi])
        return [{"t": self.rows[i]["t"], "amount": self.rows[i]["amount"]}
                for i in positions[:8]]

    def totals(self, query):
        start, stop = query
        hits = []
        for key, (times, positions, prefix) in self.regions.items():
            lo = bisect_left(times, start)
            hi = bisect_left(times, stop, lo)
            if lo < hi:
                hits.append((positions[lo], {"key": key, "count": hi - lo,
                                             "sum": prefix[hi] - prefix[lo]}))
        hits.sort()
        return [record for _, record in hits]


    def counts(self, query):
        # A specialized alternative for this fixed query shape. Subtract each
        # excluded region once from the count for the chosen active status.
        active, a, b, lo, hi = query
        by_region = self.by_status_region[active]
        ticks = self.by_status[active]
        count = bisect_left(ticks, hi) - bisect_left(ticks, lo)
        for name in ((a,) if a == b else (a, b)):
            ticks = by_region.get(name, ())
            count -= bisect_left(ticks, hi) - bisect_left(ticks, lo)
        return count


class Queries:
    """Validate, plan and execute on each call. No query-result cache."""

    def __init__(self, rows):
        self.table = Table(
            rows, schema=SCHEMA, indexed=("account",), monotone=("t",),
            ranged=("amount",), bitmap=("region", "active"), windows=(("region", "amount"),)
        )

    def lookup(self, query):
        account, minimum = query
        return self.table.prepare_filter(
            where=(("account", "eq", account), ("active", "eq", True),
                   ("amount", "ge", minimum)), select=("t", "amount"), limit=8
        )

    def interval(self, query):
        start, stop = query
        return self.table.prepare_filter(
            where=(("t", "ge", start), ("t", "lt", stop), ("active", "eq", True)),
            select=("account", "amount"), limit=12
        )

    def band(self, query):
        low, high = query
        return self.table.prepare_filter(
            where=(("amount", "ge", low), ("amount", "lt", high), ("active", "eq", True)),
            select=("t", "amount"), limit=8
        )

    def totals(self, query):
        start, stop = query
        return self.table.prepare_group(
            "region", "amount", where=(("t", "ge", start), ("t", "lt", stop))
        )

    def counts(self, query):
        active, a, b, lo, hi = query
        return self.table.prepare_count(
            where=(("t", "ge", lo), ("t", "lt", hi), ("active", "eq", active),
                   ("region", "ne", a), ("region", "ne", b))
        )

    def early(self, query):
        minimum, = query
        return self.table.prepare_filter(
            where=(("active", "eq", True), ("amount", "ge", minimum)),
            select=("t", "amount"), limit=8
        )


def _build(factory, rows, repeats):
    ns = []
    for i in range(repeats):
        gc.collect()
        start = perf_counter_ns()
        obj = factory(rows)
        ns.append(perf_counter_ns() - start)
        if i != repeats - 1:
            if hasattr(obj, "close"):
                obj.close()
            del obj
    return obj, ns


def _verify(actual, expected, label):
    if type(expected) is int:
        if type(actual) is not int or actual != expected:
            raise AssertionError(f"{label} returned {actual!r}, expected {expected}")
        return
    if type(actual) is not list or len(actual) != len(expected):
        raise AssertionError(f"{label} returned wrong result shape")
    for row, ref in zip(actual, expected):
        if (type(row) is not dict or list(row) != list(ref)
                or any(type(row[k]) is not type(v) or row[k] != v for k, v in ref.items())):
            raise AssertionError(f"{label} mismatch, got {row!r} expected {ref!r}")


def _time(fn, args, loops):
    begin = perf_counter_ns()
    for _ in range(loops):
        for arg in args:
            fn(arg)
    return perf_counter_ns() - begin


def _workload(task, queries, engines, repeats):
    make_plan = getattr(engines["table"], task)
    plans = [make_plan(q) for q in queries]
    paths = {name: (getattr(obj, task), queries) for name, obj in engines.items()
             if name != "table"}
    paths["table"] = (lambda q: make_plan(q).execute(), queries)
    paths["prepared"] = (lambda p: p.execute(), plans)
    returned = 0
    for i, query in enumerate(queries):
        expected = paths["scan"][0](query)
        returned += 1 if type(expected) is int else len(expected)
        for name, (fn, args) in paths.items():
            _verify(fn(args[i]), expected, f"{name} {task} query {i}")
    # The fastest methods need multiple batches for a useful clock interval.
    loops = {name: max(1, min(100, ceil(1_000_000 / max(1, _time(fn, args, 1)))))
             for name, (fn, args) in paths.items()}
    samples = {name: [] for name in paths}
    order = list(paths)
    for _ in range(repeats):
        for name in order:
            fn, args = paths[name]
            elapsed = _time(fn, args, loops[name])
            samples[name].append(elapsed / (loops[name] * len(args)))
        order = order[1:] + order[:1]
    cost = {name: median(values) for name, values in samples.items()}
    return {
        "rows_returned": returned,
        "median_ns_per_query": cost,
        "samples_ns_per_query": samples,
        "scan_over_table": cost["scan"] / cost["table"],
    }


def _fresh_batches(factories, rows, queries, repeats):
    """Time construction and one full mixed workload in the same interval."""
    order = list(factories)
    samples = {name: [] for name in order}
    for _ in range(repeats):
        for name in order:
            gc.collect()
            start = perf_counter_ns()
            engine = factories[name](rows)
            try:
                for task in TASKS:
                    method = getattr(engine, task)
                    if name == "table":
                        for query in queries[task]:
                            method(query).execute()
                    else:
                        for query in queries[task]:
                            method(query)
                samples[name].append(perf_counter_ns() - start)
            finally:
                if name == "sqlite":
                    engine.close()
                del method, engine
        order = order[1:] + order[:1]
    return samples


def run(size=12000, count=48, repeats=5, seed=2026, sqlite=False):
    if min(size, count, repeats) < 1:
        raise ValueError("Rows, queries and repeats must be positive")
    rows, queries = fixture(size, count, seed)
    engines = {"scan": Scan(rows)}
    build_samples = {"scan": [0] * repeats}
    factories = {"manual": Manual, "table": Queries}
    sql_version = None
    if sqlite:
        import sqlite3
        sql_version = sqlite3.sqlite_version
        if __package__:
            from .sqlite_reference import SqlReference
        else:
            from sqlite_reference import SqlReference
        factories["sqlite"] = SqlReference
    try:
        for key, factory in factories.items():
            engines[key], build_samples[key] = _build(factory, rows, repeats)
        tasks = {key: _workload(key, queries[key], engines, repeats) for key in TASKS}
    finally:
        if "sqlite" in engines:
            engines["sqlite"].close()
    build = {k: median(v) for k, v in build_samples.items()}
    engines.clear()
    fresh = _fresh_batches({"scan": Scan, **factories}, rows, queries, repeats)
    batch = {name: median(times) for name, times in fresh.items()}
    for result in tasks.values():
        times = result["median_ns_per_query"]
        saved = times["scan"] - times["table"]
        result["queries_to_recover_table_build"] = ceil(build["table"] / saved) if saved > 0 else None
    return {
        "python": platform.python_implementation() + " " + platform.python_version(),
        "sqlite_version": sql_version,
        "rows": size, "queries_per_task": count, "repeats": repeats, "seed": seed,
        "median_build_ns": build, "build_samples_ns": build_samples,
        "tasks": tasks, "median_fresh_batch_ns": batch,
        "fresh_batch_samples_ns": fresh,
        "fresh_scan_over_table": batch["scan"] / batch["table"],
    }


def _show(stats):
    print(f'{stats["python"]}   rows={stats["rows"]}   queries/task={stats["queries_per_task"]}'
          f'   repeats={stats["repeats"]}   seed={stats["seed"]}')
    if stats["sqlite_version"]:
        print("SQLite", stats["sqlite_version"])
    build = stats["median_build_ns"]
    names = [*build, "prepared"]
    print("Build ms    " + " ".join(f"{name}={ns/1e6:.3f}" for name, ns in build.items()))
    print("Query µs    " + "".join(f"{name:>11}" for name in names)
          + "  scan/table   recover    outputs")
    for name, record in stats["tasks"].items():
        cost = record["median_ns_per_query"]
        payoff = record["queries_to_recover_table_build"]
        print(f"{name:<12}" + "".join(f"{cost[n]/1000:11.3f}" for n in names)
              + f' {record["scan_over_table"]:10.2f}x {str(payoff or "n/a"):>9}'
              + f' {record["rows_returned"]:10}')
    print("Measured mixed ms including one build    " + " ".join(
        f"{name}={ns/1e6:.3f}" for name, ns in stats["median_fresh_batch_ns"].items()))
    print(f'Measured mixed scan/table = {stats["fresh_scan_over_table"]:.2f}x')
    print("table includes validation, planning and execution. prepared reuses each plan.")
    print("recover estimates queries of that kind to repay the full table build vs scan.")
    print("All methods matched the ordered records or exact scalar counts before timing.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=12000)
    parser.add_argument("--queries", type=int, default=48, help="number per workload")
    parser.add_argument("--repeat", type=int, default=5)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--sqlite", action="store_true", help="add in-memory sqlite3 comparator")
    parser.add_argument("--json", action="store_true", help="include every timing sample")
    args = parser.parse_args()
    if min(args.rows, args.queries, args.repeat) < 1:
        parser.error("rows, queries and repeat must be positive")
    report = run(args.rows, args.queries, args.repeat, args.seed, args.sqlite)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        _show(report)


if __name__ == "__main__":
    main()
