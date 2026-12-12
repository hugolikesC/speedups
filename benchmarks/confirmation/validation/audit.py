"""Rebuild a balanced batch comparison from raw, per-round observations."""
from __future__ import annotations

import argparse
from collections import Counter
from decimal import Context, Decimal, localcontext
from fractions import Fraction
import json
from math import isfinite, prod
from pathlib import Path
import sys


FIXED = ("direct", "tight", "grouped", "cached", "onepass", "bulk", "compact")


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _names(names, label):
    _require(type(names) is list and names and
             all(type(s) is str and s.strip() for s in names),
             f"{label} must be a nonempty list of names")
    _require(len(set(names)) == len(names), f"{label} contains a duplicate name")
    return names


def _median2(samples):
    # There are an even number of rounds. Keep the half-nanosecond exact.
    ordered = sorted(samples)
    i = len(ordered) // 2
    return ordered[i-1] + ordered[i]


def _half(x):
    if x % 2 == 0:
        return x // 2
    if x.bit_length() <= 53:
        return x / 2
    return f"{x // 2}.5"


def _ratio(a, b, degree=1):
    # Only reported ratios need rounding. Rankings and tests use integers.
    with localcontext(Context(prec=64)):
        value = Decimal(a) / Decimal(b)
        if degree != 1:
            value = value ** (Decimal(1) / degree)
        display = float(value)
        return display if isfinite(display) and display > 0 else str(value)


def _case(case, methods, prefix):
    _require(type(case) is dict, "case must be an object")
    name, n, keys = (case.get(k) for k in ("name", "n", "keys"))
    _require(type(name) is str and name.strip(), "invalid case name")
    name = prefix + name
    _require(type(n) is int and type(keys) is int and
             (0 < keys <= n or n == keys == 0), f"{name} has invalid n or keys")
    rounds = case.get("rounds")
    m = len(methods)
    _require(type(rounds) is list and len(rounds) == 2*m,
             f"{name} must have exactly {2*m} rounds")

    names = set(methods)
    positions, neighbors = Counter(), Counter()
    durations = {k: [] for k in methods}
    calls = {k: [] for k in methods}
    for i, row in enumerate(rounds, 1):
        where = f"{name} round {i}"
        _require(type(row) is dict, f"{where} must be an object")
        order = _names(row.get("order"), f"{where} order")
        _require(set(order) == names, f"{where} is not a method permutation")
        positions.update(enumerate(order))
        neighbors.update(zip(order, order[1:]))
        results = row.get("results")
        _require(type(results) is dict and set(results) == names,
                 f"{where} result names do not match methods")
        for method, pair in results.items():
            label = f"{where} method {method}"
            _require(type(pair) is list and len(pair) == 2 and
                     all(type(x) is int for x in pair), f"{label} needs [ns, calls] integers")
            ns, count = pair
            _require(ns > 0, f"{label} duration must be positive")
            low = n if method in FIXED[:2] else keys
            high = keys if method in FIXED[2:] and method != "cached" else n
            _require(low <= count <= high, f"{label} calls outside [{low}, {high}]")
            durations[method].append(ns)
            calls[method].append(count)

    for a in methods:
        for j in range(m):
            _require(positions[j, a] == 2, f"{name} position {j} unbalanced for {a}")
        for b in methods:
            if a != b:
                _require(neighbors[a, b] == 2, f"{name} adjacent pair {a}, {b} unbalanced")

    mids = {k: _median2(v) for k, v in durations.items()}
    direct = min(FIXED[:2], key=lambda k: (mids[k], k))
    control = min(FIXED, key=lambda k: (mids[k], k))
    return {
        "name": name, "n": n, "keys": keys, "rounds": len(rounds),
        "direct": direct, "control": control,
        "median_ns": {k: _half(v) for k, v in mids.items()},
        "median_ns_x2": mids,
        "call_range": {k: [min(v), max(v)] for k, v in calls.items()},
        "beats_direct": [k for k in methods if mids[direct] > mids[k]],
        "beats_control": [k for k in methods if mids[control] > mids[k]],
        "beats_direct_gt10": [k for k in methods if 10*mids[direct] > 11*mids[k]],
        "beats_control_gt10": [k for k in methods if 10*mids[control] > 11*mids[k]],
        "vs_direct": {k: _ratio(mids[direct], v) for k, v in mids.items()},
        "vs_control": {k: _ratio(mids[control], v) for k, v in mids.items()},
    }


def _run(data, prefix):
    _require(type(data) is dict, "run must be an object")
    methods = _names(data.get("methods"), "methods")
    controls = _names(data.get("controls"), "controls")
    candidates = _names(data.get("candidates"), "candidates")
    _require(controls[:2] == list(FIXED[:2]) and set(controls) == set(FIXED),
             "expected all seven controls starting with direct and tight")
    _require(data.get("reference") == "package", "reference must be package")
    partition = _names(controls + candidates + ["package"], "method partition")
    _require(set(partition) == set(methods), "method partition mismatch")
    cases = data.get("cases")
    _require(type(cases) is list and cases, "cases must be a nonempty list")
    rows = [_case(c, methods, prefix) for c in cases]
    _names([r["name"] for r in rows], "cases")
    return methods, controls, candidates, rows


def _stats(rows, ref, values):
    ratios = [(a, b) for a, b in zip(ref, values)]
    worst = min(range(len(rows)),
                key=lambda i: (Fraction(*ratios[i]), rows[i]["name"]))
    x, y = ratios[worst]
    return {
        "wins": sum(a > b for a, b in ratios),
        "ties": sum(a == b for a, b in ratios),
        "wins_gt10": sum(10*a > 11*b for a, b in ratios),
        "geomean": _ratio(prod(ref), prod(values), len(values)),
        "worst_ratio": _ratio(x, y),
        "worst_case": rows[worst]["name"],
        "worst_slowdown": _ratio(y, x),
        "ratio_of_totals": _ratio(sum(ref), sum(values)),
    }


def _report(methods, controls, candidates, rows, runs):
    times = {k: [r["median_ns_x2"][k] for r in rows] for k in methods}
    direct = [r["median_ns_x2"][r["direct"]] for r in rows]
    control = [r["median_ns_x2"][r["control"]] for r in rows]
    # The best-control numerator and the root degree are common to all
    # methods. Smaller products give higher scores, even for rounded ties.
    by_product = {k: (prod(t), k) for k, t in times.items()}
    by_total = {k: (sum(t), k) for k, t in times.items()}
    ranking = sorted(candidates, key=by_product.get)
    return {
        "runs": runs, "n_cases": len(rows), "controls": list(controls),
        "candidates": list(candidates), "reference": "package",
        "winner": ranking[0], "ranking": ranking,
        "best_single_control": min(controls, key=by_product.get),
        "best_total_control": min(controls, key=by_total.get),
        "total_direct_ns": _half(sum(direct)), "total_control_ns": _half(sum(control)),
        "methods": {k: {
            "total_ns": _half(sum(v)), "total_ns_x2": sum(v),
            "vs_direct": _stats(rows, direct, v),
            "vs_control": _stats(rows, control, v),
        } for k, v in times.items()},
        "cases": rows,
    }


def audit(data):
    """Validate one raw run and return a new JSON-ready report."""
    return _report(*_run(data, ""), runs=1)


def audit_many(datasets):
    """Pool equally sized runs without averaging away seed-specific cases."""
    _require(type(datasets) is list and datasets, "expected a nonempty list of runs")
    combined = []
    for i, data in enumerate(datasets, 1):
        m, c, k, rows = _run(data, f"{i}:")
        names = {r["name"].split(":", 1)[1] for r in rows}
        if i == 1:
            methods, controls, candidates, expected = m, c, k, names
        else:
            _require(set(m) == set(methods), f"run {i} has different methods")
            _require(names == expected, f"run {i} has different case names")
        combined.extend(rows)
    return _report(methods, controls, candidates, combined, runs=len(datasets))


def _unique(pairs):
    obj = {}
    for k, v in pairs:
        _require(k not in obj, f"duplicate JSON key {k!r}")
        obj[k] = v
    return obj


def _nonfinite(value):
    raise ValueError(f"invalid JSON number {value}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", help="raw JSON files, or - for stdin")
    args = parser.parse_args()
    try:
        runs = []
        for name in args.files:
            raw = sys.stdin.read() if name == "-" else Path(name).read_text(encoding="utf-8")
            runs.append(json.loads(raw, object_pairs_hook=_unique, parse_constant=_nonfinite))
        report = audit(runs[0]) if len(runs) == 1 else audit_many(runs)
        print(json.dumps(report, indent=2, allow_nan=False))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
