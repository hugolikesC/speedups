"""Report complete-stream medians, execution counts and baseline sensitivity."""
from __future__ import annotations

from decimal import Context, Decimal, localcontext
from fractions import Fraction
import json
from math import prod

VERSIONS = {"315": "3.15.3", "310": "3.10.22", "313": "3.13.18"}
BASIC = ("direct", "flush", "validate")


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def unique(pairs):
    d = dict(pairs)
    require(len(d) == len(pairs), "duplicate JSON key")
    return d


def nonfinite(token):
    raise ValueError(token)


def load(folder, split, tag, seeds, verify):
    files = [f"{split}-{tag}-{seed}.json" for seed in seeds]
    runs = []
    for f, seed in zip(files, seeds):
        run = json.loads((folder / f).read_bytes(), object_pairs_hook=unique,
                         parse_constant=nonfinite)
        require((run["stage"], run["python"], run["seed"]) == (split, VERSIONS[tag], seed),
                "unexpected metadata")
        verify(run)
        runs.append(run)
    first = runs[0]
    for r in runs[1:]:
        for key in ("methods", "python", "hash_seed", "machine", "os", "sources"):
            require(r[key] == first[key], f"inconsistent {key}")
        require([c["name"] for c in r["cases"]] == [c["name"] for c in first["cases"]],
                "different case list across seeds")
    return files, runs


def median2(c, method):
    a = sorted(t["ns"][method] for t in c["rounds"])
    n = len(a)
    require(n > 0 and n % 2 == 0 and all(type(x) is int and x > 0 for x in a), "times")
    return a[n // 2 - 1] + a[n // 2]


def score(a, b):
    pairs = list(zip(a, b, strict=True))
    with localcontext(Context(prec=64)):
        gm = (Decimal(prod(a)) / Decimal(prod(b))) ** (Decimal(1) / len(pairs))
    return dict(geomean=float(gm), wins=sum(x > y for x, y in pairs),
                ties=sum(x == y for x, y in pairs),
                wins_gt10=sum(10*x > 11*y for x, y in pairs),
                worst=float(min(Fraction(x, y) for x, y in pairs)),
                total_ns_x2=sum(b), observations=len(pairs))


def comparison(files, runs, controls=BASIC, extra=()):
    records = [(r["seed"], c) for r in runs for c in r["cases"]]
    times = {m: [median2(c, m) for _, c in records] for m in runs[0]["methods"]}
    baselines = {"Direct": times["direct"]}
    names = {}
    for name, fixed in (("Best", controls), ("Strong", extra)):
        if not fixed:
            continue
        names[name] = [min(fixed, key=lambda m: (times[m][i], m)) for i in range(len(records))]
        baselines[name] = [times[k][i] for i, k in enumerate(names[name])]
    totals = {m: sum(v) for m, v in times.items()}
    single = min(controls, key=lambda k: (totals[k], k))
    scores = {m: {key: score(v, t) for key, v in baselines.items()} for m, t in times.items()}
    work = {m: [sum(c["work"][m][j] for _, c in records) for j in (0, 1)] for m in times}
    return dict(split=runs[0]["stage"], version=runs[0]["python"], files=files,
                seeds=[r["seed"] for r in runs], records=records, times=times, totals=totals,
                names=names, baselines=baselines, single=single, scores=scores, work=work)


def row(*fields):
    print("| " + " | ".join(map(str, fields)) + " |")


def table(*fields):
    row(*fields)
    row("---", *(["---:"] * (len(fields)-1)))


def ms(double):
    return f"{double / 2_000_000:.4f}"


def summary(groups, focus):
    table("Split", "Python", "Cases × seeds", "Direct ms", "Single", "Single ms",
          "Best ms", f"{focus} ms", "Direct GM", "Best GM", "Direct sum ratio", "Single sum ratio")
    for g in groups:
        t, k = g["totals"], g["single"]
        ref, s = t[focus], g["scores"][focus]
        row(g["split"], g["version"], len(g["records"]), ms(t["direct"]), k, ms(t[k]),
            ms(sum(g["baselines"]["Best"])), ms(ref), f"{s['Direct']['geomean']:.5f}",
            f"{s['Best']['geomean']:.5f}", f"{t['direct']/ref:.4f}", f"{t[k]/ref:.4f}")
    print()


def detail(g, focus, others=()):
    print(f"## {g['split'].capitalize()} on CPython {g['version']}\n")
    print("Raw observations from " + " and ".join(f"[{s}]({f})" for s, f in
                                                  zip(g["seeds"], g["files"])) + ".\n")
    fields = ["Method", "Total ms", "Calls", "Reads"]
    for label in g["baselines"]:
        fields.extend([f"{label} GM", "W/T/L", ">10%", "Worst"])
    table(*fields)
    for m, scores in g["scores"].items():
        line = [m, ms(g["totals"][m]), *g["work"][m]]
        for s in scores.values():
            w, t = s["wins"], s["ties"]
            line.extend([f"{s['geomean']:.4f}", f"{w}/{t}/{s['observations']-w-t}",
                         s["wins_gt10"], f"{1/s['worst']:.3f}"])
        row(*line)
    print()
    table("Seed and stream", "Frames", "Outputs", f"{focus} calls", "Direct ms", "Best", "Best ms",
          f"{focus} ms", "Direct ratio", "Best ratio", *(f"{m} ms" for m in others))
    for i, (seed, c) in enumerate(g["records"]):
        t = {m: times[i] for m, times in g["times"].items()}
        ref = t[focus]
        best = g["names"]["Best"][i]
        row(f"{seed} {c['name']}", c["frames"], c["outputs"], c["work"][focus][0],
            ms(t["direct"]), best, ms(t[best]), ms(ref), f"{t['direct']/ref:.4f}",
            f"{t[best]/ref:.4f}", *(ms(t[m]) for m in others))
    print()


DEFINITIONS = """Each sum includes one median per stream and seed. Single is the control
with the lowest total time. Best picks the minimum control median separately
for every observation, including its seed. Neither pays for the choice.
Ratios divide the comparison time by the tested method's time. Higher than
one favors the method. Ratios of sums weight expensive streams more heavily.
GM is the geometric mean of individual ratios with equal weights.

W/T/L counts strict wins, exact ties and losses. The next column counts ratios
strictly above 1.10. Worst is the largest method time divided by the comparison
time, so a value over one means a slowdown. Calls and reads are measured in a
separate pass. A timing-dependent method may choose a different path when
instrumented. The two seeds exercise related streams on one machine.
"""
