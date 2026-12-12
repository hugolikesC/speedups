"""Rebuild the locked batch comparison from the individual timing rounds."""
from __future__ import annotations

import json

import measure as m
from validation import audit

LOCKED = "K"
VERSIONS = ("3.15.3", "3.10.22", "3.13.18")


def load(name):
    return json.loads((m.BASE / name).read_bytes(), object_pairs_hook=audit._unique,
                      parse_constant=audit._nonfinite)


def read_group(stage, version):
    suffix = "" if stage == "development" else "-" + version.rsplit(".", 1)[0].replace(".", "")
    files = [f"{stage}{suffix}-{seed}.json" for seed in m.SEEDS]
    runs = [load(name) for name in files]
    for run, seed in zip(runs, m.SEEDS):
        m.require((run["stage"], run["python"], run["seed"]) == (stage, version, seed),
                  "wrong run metadata")
        m.require(m.verify(run) == audit.audit(run)["winner"], "ranking mismatch")
    group = audit.audit_many(runs)
    m.require(m.best(runs) == group["winner"], "pooled ranking mismatch")
    if stage == "development":
        decision = load("selected.json")
        m.require(decision["ranking"] == group["ranking"] and group["winner"] == LOCKED,
                  "locked ranking mismatch")
        for k in group["ranking"]:
            score = group["methods"][k]["vs_control"]["geomean"]
            m.require(abs(decision["scores"][k] - score) <= 1e-12, "development score")
    return stage, version, files, group


def groups():
    m.require(m.selected() == LOCKED, "unexpected choice")
    for stage in ("confirmation", "source"):
        for version in VERSIONS:
            yield read_group(stage, version)
    yield read_group("development", VERSIONS[0])


def row(*cells):
    print("| " + " | ".join(map(str, cells)) + " |")


def header(*cells):
    row(*cells)
    row("---", *(["---:"] * (len(cells) - 1)))


def ms(n):
    return f"{n / 1_000_000:.4f}"


def outcomes(s, n):
    return f"{s['wins']}/{s['ties']}/{n - s['wins'] - s['ties']}"


def summary(data):
    print("""# Testing the locked choice on new batches

[The choice](selected.json) was K. [The protocol](README.md) fixed the primary test to
the confirmation split on CPython 3.15.3. Source and development batches were already
familiar. Two seeds give related versions of the same tasks on the same machine.

Times are milliseconds. Each observation contributes one median of 30 timed calls per
method. Direct uses the faster direct loop per observation. Single uses one of the
seven fixed methods throughout a split, minimizing total time after seeing the data.
Best takes the fastest fixed method separately for each observation. The latter can
change with both case and seed. Neither comparison pays for learning which method won.

## Sums of medians

Above one favors K. Total ratios weight expensive calls more heavily than geometric
means. The primary score is the geometric mean of Best/K, with equal case weights.
""")
    header("Split", "Python", "Cases × seeds", "Direct", "Single", "Single ms", "K", "Best",
           "Direct/K", "Single/K", "Best/K GM")
    for stage, version, files, g in data:
        single = g["best_total_control"]
        direct = g["total_direct_ns"]
        cost = g["methods"][single]["total_ns"]
        k = g["methods"][LOCKED]
        t = k["total_ns"]
        row(stage, version, g["n_cases"], ms(direct), single, ms(cost), ms(t),
            ms(g["total_control_ns"]), f"{direct / t:.4f}", f"{cost / t:.4f}",
            f"{k['vs_control']['geomean']:.6f}")
    print("""
## All methods and observations

W/T/L counts strict wins, exact ties and losses. A gain over 10% means a ratio
strictly greater than 1.10. Worst is elapsed time divided by the comparator on
the least favorable observation. Candidate ranks use exact products, excluding
the seven controls and the package. Small differences can reflect timing noise.

Case rows identify the seed by its position in the linked pair of files.
K calls is the observed range of evaluations in timed rounds. Keys counts
distinct keys. K can spend time deciding to reuse a result even when it finally
evaluates every item. Each comparison includes output construction.
""")


def section(stage, version, files, g):
    print(f"### {stage.capitalize()} on Python {version}\n")
    links = [f"[{seed}]({file})" for seed, file in zip(m.SEEDS, files)]
    print("Raw runs " + " and ".join(links) + ". Candidate order " +
          ", ".join(g["ranking"]) + ".\n")
    header("Method", "Sum ms", "Direct GM", "W/T/L", ">10%", "Worst",
           "Best GM", "W/T/L", ">10%", "Worst")
    for k in [*g["controls"], g["reference"], *g["ranking"]]:
        result = g["methods"][k]
        cells = [k, ms(result["total_ns"])]
        for key in ("vs_direct", "vs_control"):
            s = result[key]
            cells.extend([f"{s['geomean']:.5f}", outcomes(s, g["n_cases"]),
                          s["wins_gt10"], f"{s['worst_slowdown']:.4f}"])
        row(*cells)
    print()
    header("Run and batch", "Rows", "Keys", "K calls", "Direct", "ms", "Best", "ms",
           "K ms", "Direct/K", "Best/K")
    for c in g["cases"]:
        low, high = c["call_range"][LOCKED]
        calls = str(low) if low == high else f"{low}–{high}"
        t = c["median_ns"]
        a, b = c["direct"], c["control"]
        row(c["name"], c["n"], c["keys"], calls, a, ms(t[a]), b, ms(t[b]),
            ms(t[LOCKED]), f"{t[a] / t[LOCKED]:.4f}", f"{t[b] / t[LOCKED]:.4f}")
    print()


def main():
    data = list(groups())
    summary(data)
    for group in data:
        section(*group)


if __name__ == "__main__":
    main()
