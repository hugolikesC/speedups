"""Rebuild all six batch tables from the public trials, without timing anything."""
from __future__ import annotations

import argparse
import json
from math import isclose

from compare import (FIXED, HASH_SEED, HERE, SEEDS, digest, load, require,
                     summarize, verify_order, verify_run)

SETS = {"selection": "Selection", "final": "Held back", "real": "Source files"}
ROSTER = json.loads((HERE / "eligibility.json").read_bytes())["passed"]
CHOICE = json.loads((HERE / "selected.json").read_bytes())


def read(split, repeat):
    filename = split + ("-repeat" if repeat else "") + ".json"
    p = HERE / filename
    data = json.loads(p.read_bytes())
    require(data["split"] == split and data["seed"] == SEEDS[repeat], "wrong split or seed")
    require(data["hash_seed"] == HASH_SEED, "hash seed mismatch")
    require(data["methods"] == [*FIXED, *ROSTER], "wrong participants")
    if split != "real":
        result = verify_run(data)
    else:
        sources = {"workload": digest(HERE / "real_cases.py"),
                   "manifest": digest(HERE / "sources.json"),
                   "runner": digest(HERE / "real.py"),
                   "selection": digest(HERE / "selection.json"),
                   "decision": digest(HERE / "selected.json")}
        require(sources["workload"] == json.loads((HERE / "seals.json").read_bytes())
                ["real_source_sha256"], "wrong corpus program")
        require(data["sources"] == sources and data["choice"] == CHOICE["choice"], "source mismatch")
        require([r["case"] for r in data["cases"]] ==
                ["source_manifest", "source_html", "source_terms", "source_imports"], "cases")
        verify_order(data["cases"], data["methods"], data["seed"])
        result = summarize(data["cases"], ROSTER)
        require(result["cases"] == data["summary"]["cases"] and
                result["top"] == data["summary"]["top"], "wrong source medians")
        for method in ROSTER:
            for k, v in result["policies"][method].items():
                require(isclose(data["summary"]["policies"][method][k], v, rel_tol=1e-12),
                        "wrong source statistic")
    if split == "selection" and not repeat:
        require(CHOICE["selection_result_sha256"] == digest(p), "decision file hash")
        require(CHOICE["choice"] == result["top"] and CHOICE["seed"] == data["seed"]
                and CHOICE["cases"] == len(data["cases"])
                and CHOICE["methods"] == data["methods"], "decision file mismatch")
        require(isclose(CHOICE["score"], result["policies"][result["top"]]["vs_best_geomean"],
                        rel_tol=1e-12), "decision score")
    return filename, data, result


def intervals(data, result):
    """Independent paired resampling for every automatic method, preserving selection."""
    groups = {c["case"]: {m: [r["results"][m][0] for r in c["rounds"]]
                          for m in data["methods"]} for c in data["cases"]}
    stats = load(HERE / "R/stats.py").summarize(groups, list(FIXED), ROSTER)
    for name, policy in result["policies"].items():
        for key, ref in (("direct", "direct"), ("best", "best_per_case")):
            x = stats["candidates"][name][ref]
            require(policy[f"wins_{key}"] == x["wins"], "win count")
            for metric in ("median", "worst", "geomean"):
                require(isclose(x[f"{metric}_ratio"], policy[f"vs_{key}_{metric}"],
                                rel_tol=1e-12), "ratio mismatch")
    return {k: stats["candidates"][CHOICE["choice"]][k] for k in
            ("direct", "strongest_fixed", "best_per_case")}


def heading():
    print("# One decision across six runs\n")
    print("We selected [method E](E/README.md) on the first 18 batches. "
          "The [decision](selected.json) stays fixed for every other row. "
          "Ratios divide reference time by method time. Higher than 1 favors the method. "
          "The four fixed options are direct, grouped, cached and one-pass evaluation. "
          "The best single method minimizes the sum of medians across that set. "
          "The best per case can change from one batch to the next.\n")
    print("## Selected policy\n")
    print("| Set | Seed | Direct wins by E | Over 10% | Best per case wins by E | Direct / E | Best per case / E |")
    print("|---|---:|---:|---:|---:|---:|---:|")


def tables(items):
    heading()
    w = CHOICE["choice"]
    for file, data, result in items:
        s = result["policies"][w]
        total = len(result["cases"])
        strong = sum(c["ns"]["direct"] * 10 > 11 * c["ns"][w] for c in result["cases"])
        print(f'| [{SETS[data["split"]]}]({file}) | {data["seed"]} | {s["wins_direct"]}/{total} | '
              f'{strong}/{total} | {s["wins_best"]}/{total} | {s["vs_direct_geomean"]:.4f}× | '
              f'{s["vs_best_geomean"]:.4f}× |')
    print("\nThe two ratio columns are geometric means across cases. "
          "The 10% column counts strict speed ratios above 1.10 against direct. "
          "A narrow win can reflect clock noise. See the [paired intervals](intervals.json) "
          "and [statistical method](R/README.md).\n")
    print("## Sums of medians in milliseconds\n")
    print("These sums give one batch to every case. They are calculated from the separate measurements.\n")
    print("| Set | Seed | Direct | Best single | Single ms | Best per case | Earlier selector | E | Direct / E | Single / E |")
    print("|---|---:|---:|---|---:|---:|---:|---:|---:|---:|")
    for _, data, result in items:
        totals = {m: sum(row["ns"][m] for row in result["cases"]) / 1e6 for m in data["methods"]}
        single = min(FIXED, key=totals.get)
        best = sum(row["ns"][row["best_fixed"]] for row in result["cases"]) / 1e6
        print(f'| {SETS[data["split"]]} | {data["seed"]} | {totals["direct"]:.3f} | {single} | '
              f'{totals[single]:.3f} | {best:.3f} | {totals["adaptive"]:.3f} | {totals[w]:.3f} | '
              f'{totals["direct"]/totals[w]:.3f}× | {totals[single]/totals[w]:.3f}× |')
    print("\n## All policies\n")
    print("Each cell gives the geometric mean against the best per case. "
          "Columns follow the seed order above. The earlier selector is the frozen 0.6 implementation.\n")
    print("| Method | Selection 1 | Selection 2 | Held back 1 | Held back 2 | Source 1 | Source 2 |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for m in ROSTER:
        label = "Earlier selector" if m == "adaptive" else f"[{m}]({m}/README.md)"
        values = [f'{r["policies"][m]["vs_best_geomean"]:.4f}×' for _, _, r in items]
        print("| " + " | ".join([label, *values]) + " |")
    print("\n## Every comparison\n")
    print("All durations below are median microseconds per batch. The calls column gives the range over "
          "all timed rounds of E. The item count gives the number of calls under direct evaluation. "
          "Different runs can take different paths on the same data.\n")
    for file, data, result in items:
        print(f'### {SETS[data["split"]]} · [seed {data["seed"]}]({file})\n')
        print("| Case | Items | Keys | E calls | Direct | Grouped | Cached | One pass | Earlier | E | Direct / E | Best / E |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for raw, r in zip(data["cases"], result["cases"]):
            c = r["case"]
            link = "real_cases.py" if data["split"] == "real" else c[0].upper() + "/README.md"
            calls = [x["results"][w][1] for x in raw["rounds"]]
            count = str(min(calls)) if min(calls) == max(calls) else f"{min(calls)}–{max(calls)}"
            ns = r["ns"]
            values = [f"{ns[m]/1000:,.2f}" for m in [*FIXED, "adaptive", w]]
            print(f'| [{c}]({link}) | {raw["size"]} | {raw["keys"]} | {count} | '
                  + ' | '.join(values)
                  + f' | {ns["direct"]/ns[w]:.3f}× | {ns[r["best_fixed"]]/ns[w]:.3f}× |')
        print()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--intervals", action="store_true", help="recompute 2,000 paired draws per set")
    args = parser.parse_args()
    items = [read(split, n) for split in SETS for n in (0, 1)]
    if args.intervals:
        out = {file: intervals(data, result) for file, data, result in items}
        print(json.dumps(out, allow_nan=False, indent=2))
    else:
        tables(items)


if __name__ == "__main__":
    main()
