"""Summaries of complete-stream timings. No resampling or timing here."""
from __future__ import annotations

from decimal import Context, Decimal, localcontext
from fractions import Fraction
from math import prod


CONTROLS = ("direct", "flush", "validate", "indexed")
LIMITS = {"tracked": (4096, 65536), "bounded": (64, 256)}
METHODS = (*CONTROLS, *LIMITS)
CUMULATIVE = ("hits", "evaluations", "invalidations", "evictions", "uncached")


def median2(record, method):
    samples = sorted(round_["ns"][method] for round_ in record["rounds"])
    middle = len(samples)//2
    return samples[middle-1] + samples[middle]


def comparison(ref, values, labels):
    ratios = [Fraction(a, b) for a, b in zip(ref, values)]
    worst = min(range(len(ratios)), key=ratios.__getitem__)
    with localcontext(Context(prec=60)):
        ratio = Decimal(prod(ref)) / Decimal(prod(values))
        mean = ratio ** (Decimal(1) / len(values))
    return {
        "geomean": float(mean),
        "ratio_of_totals": sum(ref)/sum(values),
        "wins": sum(r > 1 for r in ratios),
        "ties": sum(r == 1 for r in ratios),
        "wins_gt10": sum(10*r > 11 for r in ratios),
        "worst_ratio": float(ratios[worst]),
        "worst_slowdown": float(1 / ratios[worst]),
        "worst_case": labels[worst],
    }


def summarize(runs):
    """Equal weight per stream and seed. Keep half nanoseconds exact."""
    records = [(run["seed"], row) for run in runs for row in run["cases"]]
    labels = [f"{seed}:{row['name']}" for seed, row in records]
    times = {m: [median2(r, m) for _, r in records] for m in METHODS}
    best = [min(CONTROLS, key=lambda m: (times[m][i], m)) for i in range(len(records))]
    oracle = [times[k][i] for i, k in enumerate(best)]
    methods = {}
    for name, values in times.items():
        stats = {
            "total_ns_x2": sum(values),
            "calls": sum(row["work"][name][0] for _, row in records),
            "reads": sum(row["work"][name][1] for _, row in records),
            "vs_direct": comparison(times["direct"], values, labels),
        }
        if name in LIMITS:
            stats["vs_indexed"] = comparison(times["indexed"], values, labels)
            stats["vs_best_control"] = comparison(oracle, values, labels)
            stats["counters"] = {
                field: sum(r["stats"][name][field] for _, r in records) for field in CUMULATIVE
            }
            stats["calls_saved"] = methods["direct"]["calls"] - stats["calls"]
            stats["reads_saved"] = methods["direct"]["reads"] - stats["reads"]
        methods[name] = stats
    return {
        "stage": runs[0]["stage"], "python": runs[0]["python"],
        "seeds": [r["seed"] for r in runs], "streams": len(records),
        "outputs": sum(r["outputs"] for _, r in records),
        "best_single_control_product": min(CONTROLS, key=lambda m: (prod(times[m]), m)),
        "best_single_control_total": min(CONTROLS, key=lambda m: (sum(times[m]), m)),
        "methods": methods,
        "cases": [{
            "label": label, "best_control": best[i],
            "median_ns_x2": {m: times[m][i] for m in METHODS},
            "ratios": {m: {
                "direct": times["direct"][i]/times[m][i],
                "indexed": times["indexed"][i]/times[m][i],
                "best_control": oracle[i]/times[m][i],
            } for m in LIMITS},
        } for i, label in enumerate(labels)],
    }
