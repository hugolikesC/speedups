"""Evaluate all eligible entries on a separately fixed source-code workload."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
from random import Random

from compare import (FIXED, HASH_SEED, HERE, IMPLEMENTATIONS, SEEDS, adaptive,
                     digest, load, measure, require, summarize, verify_order, verify_run)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--repeat", action="store_true")
    args = parser.parse_args()
    selection = HERE / "selection.json"
    decision = json.loads((HERE / "selected.json").read_bytes())
    winner = decision["choice"]
    require(digest(selection) == decision["selection_result_sha256"], "selection changed")
    raw_selection = json.loads(selection.read_bytes())
    require(raw_selection["split"] == "selection" and raw_selection["seed"] == SEEDS[0],
            "primary selection required")
    require(verify_run(raw_selection)["top"] == winner, "wrong winner")
    manifest = json.loads((HERE / "seals.json").read_bytes())
    path = HERE / "real_cases.py"
    require(digest(path) == manifest["real_source_sha256"], "source workload changed")
    eligible = json.loads((HERE / "eligibility.json").read_bytes())["passed"]
    sources = {"workload": digest(path), "manifest": digest(HERE / "sources.json"),
               "runner": digest(Path(__file__)), "selection": digest(selection),
               "decision": digest(HERE / "selected.json")}
    if args.report:
        data = json.loads(args.report.read_bytes())
        require(data["methods"] == [*FIXED, *eligible], "roster changed")
        require(data["choice"] == winner and data["sources"] == sources,
                "changed selection or workload")
        require(data["seed"] in SEEDS and data["hash_seed"] == HASH_SEED, "unexpected seed")
        cases = data["cases"]
        require(data["split"] == "real" and len(cases) >= 3 and
                len({r["case"] for r in cases}) == len(cases), "case list")
        verify_order(cases, data["methods"], data["seed"])
        stats = summarize(cases, eligible)
        require(stats["top"] == data["summary"]["top"] and
                stats["cases"] == data["summary"]["cases"], "recorded medians disagree")
        print("Selected policy", winner)
        for row in stats["cases"]:
            t = row["ns"]
            best = row["best_fixed"]
            print(f'{row["case"]} direct {t["direct"]/1e6:.4f} ms, '
                  f'{best} {t[best]/1e6:.4f} ms, {winner} {t[winner]/1e6:.4f} ms, '
                  f'{t["direct"]/t[winner]:.3f}x direct, {t[best]/t[winner]:.3f}x best')
        return

    if os.environ.get("PYTHONHASHSEED") != HASH_SEED:
        parser.error(f"set PYTHONHASHSEED={HASH_SEED} before starting Python")
    seed = SEEDS[int(args.repeat)]
    rng = Random(seed)
    methods = dict(FIXED)
    if "adaptive" in eligible:
        methods["adaptive"] = adaptive
    for k in IMPLEMENTATIONS:
        if k in eligible:
            methods[k] = load(HERE / k / "candidate.py").run
    require(list(methods) == [*FIXED, *eligible], "method order")
    rows = [measure(case, methods, rng) for case in load(path).cases(seed)]
    require(len(rows) >= 3 and len({r["case"] for r in rows}) == len(rows), "source cases")
    verify_order(rows, list(methods), seed)
    data = {"split": "real", "choice": winner, "seed": seed, "hash_seed": HASH_SEED,
            "python": platform.python_version(), "machine": platform.machine(),
            "os": platform.system(), "sources": sources, "methods": list(methods),
            "summary": summarize(rows, eligible), "cases": rows}
    print(json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
