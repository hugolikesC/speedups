"""Reconstruct stress results, with matched controls and every individual median."""
from copy import deepcopy
import sys

import trial as x
from trial import m, t, require


def groups():
    builds = {}
    for stage, seeds in x.STAGES:
        for tag in t.VERSIONS:
            files, runs = t.load(x.HERE, stage, tag, seeds, x.verify)
            for run in runs:
                stamp = run["machine"], run["os"], run["build_ns"]
                require(builds.setdefault(tag, stamp) == stamp, "same-build mismatch")
            g = t.comparison(files, runs, controls=x.METHODS[:4])
            g.update(stage=stage, k=int(stage.split("-")[1]), build=builds[tag])
            yield g


def line(g, name=None):
    if name is None:
        values = g["totals"]
        best = sum(g["baselines"]["Best"])
    else:
        i, = [i for i, (_, c) in enumerate(g["records"]) if c["name"] == name]
        values = {key: row[i] for key, row in g["times"].items()}
        best = g["baselines"]["Best"][i]
    t.row(g["k"], g["version"], *(t.ms(values[key]) for key in x.METHODS),
          *(f"{values[key]/values['trim']:.4f}" for key in ("chain", "lru", "c_lru")),
          f"{best/values['trim']:.4f}")


def overview(data):
    for prefix, title, name in (("grid", "Single requests cycling through K + 1 IDs",
                                  "q-over-single"),
                                ("apps", "Twelve familiar applications, two seeds", None)):
        print("## " + title + "\n")
        t.table("K", "CPython", *(key + " ms" for key in x.METHODS),
                "Chain / trim", "LRU / trim", "C LRU / trim", "Best / trim")
        for g in sorted(data, key=lambda g: -g["k"] if name else g["k"]):
            if g["stage"].startswith(prefix):
                line(g, name)
        print()
    print("## Once per interpreter, outside the application timers\n")
    t.table("CPython", "Machine", "System", "Flat ms", "Chain ms", "Driver ms", "Trim ms")
    seen = set()
    for g in data:
        version = g["version"]
        if version in seen:
            continue
        seen.add(version)
        machine, system, build = g["build"]
        t.row(version, machine, system,
              *(f"{build[key]/1e6:.3f}" for key in ("flat", "chain", "invoke", "trim")))
    print()


def details(g):
    print(f"## {g['stage']} · CPython {g['version']}\n")
    print("Raw timings for " + " and ".join(
        f"[{s}]({f})" for s, f in zip(g["seeds"], g["files"], strict=True)) + ".\n")
    t.table("Control", "Total ms", "Calls", "Time / trim", "GM", "Trim W/T/L", "Trim worst")
    times = g["times"]
    for key in x.METHODS:
        score = t.score(times[key], times["trim"])
        w, ties = score["wins"], score["ties"]
        t.row(key, t.ms(g["totals"][key]), g["work"][key][0],
              f"{g['totals'][key]/g['totals']['trim']:.4f}", f"{score['geomean']:.4f}",
              f"{w}/{ties}/{len(g['records'])-w-ties}", f"{1/score['worst']:.4f}")
    print()
    t.table("Seed and stream", "Lists", "Requests", "IDs", "Peak", "LRU calls", "Batch calls",
            *(key + " ms" for key in x.METHODS), "Chain / trim", "Best")
    for i, (seed, c) in enumerate(g["records"]):
        work = c["work"]
        t.row(f"{seed} {c['name']}", c["frames"], c["outputs"], work["direct"][1], c["peak"],
              work["lru"][0], work["trim"][0], *(t.ms(times[key][i]) for key in x.METHODS),
              f"{times['chain'][i]/times['trim'][i]:.4f}", g["names"]["Best"][i])
    print()


def negative():
    original = x.read("grid-1024-315-469511.json")
    x.verify(original)
    changes = [
        (("build_ns", "trim"), 0, True),
        (("cases", 0, "rounds", 0, "ns", "c_lru"), True, True),
        (("cases", 0, "rounds", 1, "ns", "trim"), 11, False),
        (("cases", 2, "rounds", 0, "order"), [], True),
        (("cases", 2, "work", "trim", 0), 0, True),
        (("cases", 3, "work", "c_direct", 1), 0, True),
        (("cases", 4, "answer_sha256"), "0" * 64, True),
        (("stage",), "grid-2048", True),
        (("methods", 3), "other", True),
        (("sources", "trial.py"), "0" * 64, True),
    ]
    for path, value, rehash in changes:
        data = deepcopy(original)
        field = data
        for name in path[:-1]:
            field = field[name]
        field[path[-1]] = value
        if rehash:
            data["sha256"] = m.signature(data)
        try:
            x.verify(data)
        except ValueError:
            continue
        raise AssertionError(f"missed change at {path}")
    print(f"Rejected {len(changes)} altered records.")


def main():
    data = list(groups())
    print("""# Avoiding a rebuild after every small overflow

[Plan](PLAN.md) · [Methods and limitations](README.md)

The first row is the planned stress comparison. The second table sums
the per-stream medians for all familiar applications. Every stream runs
from a cold cache. A median uses 14 measured rounds after two warmups.
All controls include iterator creation, calls and ordered output.
Input preparation, building, loading and checking outputs are separate.

Direct and LRU use list and map. Their C driver counterparts use an
explicit call loop over each list. Flat, chain and trim use delayed
eviction and make identical evaluator calls in the same order. Best
picks the lowest median among the two direct and two LRU controls at
each observation. Peak counts reusable answers during the widest union
of incoming entries and requested IDs. GM averages ratios geometrically.
A ratio above one favors trim. W/T/L counts trim wins, ties and losses.
Trim worst is the largest reverse ratio, trim divided by the control.
""")
    overview(data)
    for g in data:
        details(g)
    print("[Back to the study](README.md)")


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        negative()
    else:
        require(len(sys.argv) == 1, "use --check or no arguments")
        main()
