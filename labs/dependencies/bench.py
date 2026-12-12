"""Wall times for async dependency graphs with deterministic local work.

A sample includes fresh worker construction, planning (except direct), task
execution and retrieval in declaration order. Oracle generation and validation
are outside this interval. Zero delay still includes sleep(0), bookkeeping and
payload hashes. The ideal lower bound ignores jitter and all such overheads.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
from statistics import median
from time import perf_counter

if __package__:
    from .execution import run
    from .fixtures import Fixture, Worker, fixtures
    from .planning import build_plan
else:
    from execution import run
    from fixtures import Fixture, Worker, fixtures
    from planning import build_plan


METHODS = ("direct", "serial", "levels", "fifo", "critical")


async def direct(case: Fixture, worker: Worker):
    """The fixture supplies a valid order, allowing a plain sequential loop."""
    values = {}
    for node in case.nodes:
        inputs = {d: values[d] for d in node.deps}
        values[node.name] = await worker.call(node.name, inputs)
    return tuple(values.values())


async def trial(case: Fixture, expected: dict[str, str], limit: int, method: str):
    cap = 1 if method in ("direct", "serial") else limit
    start = perf_counter()
    worker = Worker(case, cap)
    if method == "direct":
        ready = perf_counter()
        output = await direct(case, worker)
        report = None
    else:
        plan = build_plan(case.nodes)
        ready = perf_counter()
        report = await run(plan, worker.call, limit=limit, policy=method)
        output = report.results()
    end = perf_counter()

    prefix = f"{case.name}/{method}"
    if report is not None:
        if not report.ok or report.errors:
            raise RuntimeError(f"{prefix} failed: {report.errors}")
        if tuple(report.values) != tuple(expected) or report.values != expected:
            raise RuntimeError(f"{prefix} failed to preserve declaration order or values")
        if len(report.order) != len(expected) or set(report.order) != set(expected):
            raise RuntimeError(f"{prefix} did not launch all tasks exactly once")
        if not worker.peak <= report.peak <= cap:
            raise RuntimeError(f"{prefix} inconsistent concurrency report")
    if output != tuple(expected.values()) or worker.finished != expected:
        raise RuntimeError(f"{prefix} returned unexpected values")
    if worker.started != set(expected) or worker.active or not 1 <= worker.peak <= cap:
        raise RuntimeError(f"{prefix} failed concurrency or completion check")
    return {
        "method": method,
        "wall_ms": (end - start) * 1000,
        "setup_ms": (ready - start) * 1000,
        "execution_and_results_ms": (end - ready) * 1000,
        "worker_peak": worker.peak,
    }


async def benchmark(*, limit: int, repeats: int, unit_ms: float, case_name: str | None = None):
    """Rotate method order between repetitions and between independent cases."""
    if limit < 1 or repeats < 1:
        raise ValueError("limit and repeats must be positive")
    rows = []
    for index, case in enumerate(fixtures(unit_ms)):
        # Preserve the selected fixture's original rotation in single-case runs.
        if case_name is not None and case.name != case_name:
            continue
        expected = case.oracle()
        samples = []
        for rep in range(repeats):
            offset = (index + rep) % len(METHODS)
            for method in METHODS[offset:] + METHODS[:offset]:
                samples.append(await trial(case, expected, limit, method))

        medians = {p: median(s["wall_ms"] for s in samples if s["method"] == p)
                   for p in METHODS}
        work = 1000 * math.fsum(case.service.values())
        path = 1000 * case.path_time()
        plan = build_plan(case.nodes)
        rows.append({
            "fixture": case.name,
            "tasks": len(case.nodes),
            "edges": sum(len(n.deps) for n in case.nodes),
            "levels": len(plan.levels),
            "work_ms": work,
            "path_ms": path,
            "estimated_path_ms": plan.critical_duration * 1000,
            "ideal_lower_bound_ms": max(work / limit, path),
            "sink_digest": expected["sink"],
            "median_wall_ms": medians,
            "speedup_over": {p: medians[p] / medians["critical"]
                             for p in METHODS if p != "critical"},
            "samples": samples,
        })
    if not rows:
        raise ValueError(f"unknown fixture {case_name!r}")
    return {"workload": "local asyncio.sleep", "limit": limit, "repeats": repeats,
            "unit_ms": unit_ms, "cases": rows}


def render(data):
    print(f"Local asyncio.sleep   limit={data['limit']}   repeats={data['repeats']}   "
          f"unit={data['unit_ms']:g} ms")
    print("Median wall time in ms including setup and ordered results. "
          "Ratios divide by critical.")
    print("fixture        V   E   L    work    path   bound   direct   serial"
          "   levels     fifo critical   D/C   S/C   L/C   F/C")
    for row in data["cases"]:
        times = "".join(f"{row['median_wall_ms'][p]:9.2f}" for p in METHODS)
        ratios = "".join(f"{row['speedup_over'][p]:6.2f}" for p in METHODS[:-1])
        print(f"{row['fixture']:13}{row['tasks']:3}{row['edges']:4}{row['levels']:4}"
              f"{row['work_ms']:8.1f}{row['path_ms']:8.1f}"
              f"{row['ideal_lower_bound_ms']:8.1f}{times}{ratios}")
    print("V, E, L count tasks, edges and levels. The ideal bound is "
          "max(work / limit, path) using the synthetic delays.")
    print("Every run matched the ordered oracle and passed concurrency checks.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true",
                        help="default to one repetition with 1 ms ticks")
    parser.add_argument("--limit", type=int, default=4, help="concurrency cap (default 4)")
    parser.add_argument("--repeats", type=int, help="runs per case and method (default 5)")
    parser.add_argument("--unit-ms", type=float, help="milliseconds per tick (default 4)")
    parser.add_argument("--json", action="store_true", help="include individual samples")
    parser.add_argument("--case", choices=tuple(c.name for c in fixtures()),
                        help="run only the named fixture (default all)")
    args = parser.parse_args(argv)
    repeats = args.repeats if args.repeats is not None else (1 if args.quick else 5)
    unit = args.unit_ms if args.unit_ms is not None else (1.0 if args.quick else 4.0)
    if args.limit < 1 or repeats < 1 or not math.isfinite(unit * 18) or unit / 1000 <= 0:
        parser.error("limit, repeats and unit-ms must be positive and finite")
    data = asyncio.run(benchmark(limit=args.limit, repeats=repeats, unit_ms=unit,
                                 case_name=args.case))
    if args.json:
        print(json.dumps(data, indent=2, allow_nan=False))
    else:
        render(data)


if __name__ == "__main__":
    main()
