"""Fresh, disjoint generated requests. Only the selected route runs on an item."""
import argparse
import json
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter_ns

from gate import Selector, guarded
from workloads import SIZE, STEPS, TASKS, stream

MODES = ("direct", "always", "online", "hint", "bad_hint", "pooled")


def trial(task, mode, seed, serial):
    base = task.removesuffix("_single")
    direct, guard, hints, wrong = TASKS[base]
    data = list(stream(base, seed, serial))
    channels = len(data) // STEPS
    width = SIZE
    if base != task:
        data = [(c, [x], [y]) for c, xs, ys in data for x, y in zip(xs, ys, strict=True)]
        width = 1
    cold = 6 * channels * SIZE // width
    cut = len(data) // 2
    groups = (None,) if mode == "pooled" else tuple(range(channels))
    out = []
    routes = []
    clock = perf_counter_ns
    elapsed = 0
    start = clock()
    switch = None
    if mode not in ("direct", "always"):
        prior = hints if mode == "hint" else wrong if mode == "bad_hint" else None
        switch = Selector(direct, guard, hints=prior, seed=seed ^ 809)
    for lo, hi in ((0, cold), (cold, cut), (cut, len(data))):
        for context, items, _ in data[lo:hi]:
            if mode == "direct":
                result = [direct(x) for x in items]
            elif mode == "always":
                result = guarded(direct, guard, items)
            else:
                result = switch.batch(items, None if mode == "pooled" else context)
            out.append(result)
        elapsed += clock() - start
        if hi == cold:
            early = elapsed
        elif switch is not None:
            routes.append([switch.stats(g) for g in groups])
        start = clock()  # Diagnostics are outside the measured intervals.
    if out != [expected for _, _, expected in data]:
        raise AssertionError((task, mode, seed))
    return dict(task=task, mode=mode, seed=seed, serial=serial, width=width,
                count=len(data)*width, elapsed_ns=elapsed, cold_ns=early, cold_count=cold*width,
                stats_mid_end=routes)


def benchmark():
    order = Random(70392)
    runs = []
    serial = 0
    for task in (*TASKS, "frames_single"):
        modes = MODES if task == "frames" else MODES[:-1]
        if task == "frames_single":
            modes = MODES[:3]
        print(task, "median ns/request   first 1/16   full stream   guard %")
        for r in range(7):
            for mode in order.sample(modes, len(modes)):
                result = trial(task, mode, 13749 + r, serial)
                serial += result["count"]
                runs.append(result)
        for mode in modes:
            matches = [r for r in runs if r["mode"] == mode and r["task"] == task]
            cold = median(r["cold_ns"]/r["cold_count"] for r in matches)
            full = median(r["elapsed_ns"]/r["count"] for r in matches)
            if mode in ("direct", "always"):
                percent = 0.0 if mode == "direct" else 100.0
            else:
                percent = median(100 * sum(g[1] for g in r["stats_mid_end"][1]) / r["count"]
                                 for r in matches)
            print(f"{mode:<24}{cold:12.1f}{full:15.1f}{percent:10.1f}")
    return dict(batch_size=SIZE, steps_per_source=STEPS, rounds=7, shuffle_seed=70392,
                hint_order=["hint", "bad_hint"], selector_seed_rule="stream seed XOR 809",
                hints={k: [v[2], v[3]] for k, v in TASKS.items()},
                stats_fields=["items", "guard_attempts", "comparisons"], runs=runs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, help="also write raw elapsed nanoseconds")
    args = parser.parse_args()
    data = benchmark()
    if args.json:
        args.json.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
