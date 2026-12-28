"""Render the two audited, paired recordings as Markdown."""
import argparse
from fractions import Fraction
from math import exp, fsum, log
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as t
from trial import METHODS, SEEDS, SPECS, ensure, r

BUILDS = ("3.13", "3.15")
BASELINES = {"Direct": ("Direct",), "Memo": ("Memo",), "Tailored": ("Tailored",),
             "General": ("Direct", "Memo"), "Best": ("Direct", "Memo", "Tailored")}


def medians(row):
    """Twice the median of eight scored passes, skipping the recorded warm-up."""
    out = {}
    for method in METHODS:
        sample = sorted(ns[order.index(method)] for ns, order in
                        zip(row["ns"][1:], row["order"][1:], strict=True))
        out[method] = sample[3]+sample[4]
    return out


def fastest(cost, control):
    return min(BASELINES[control], key=cost.__getitem__)


def ratio(cost, control):
    return Fraction(cost[fastest(cost, control)], cost["Domain"])


def summary(sample, control):
    pairs = [(ratio(values, control), key) for key, values in sample]
    pairs.sort()
    n = len(pairs)
    wins = sum(x > 1 for x, _ in pairs)
    ties = sum(x == 1 for x, _ in pairs)
    gm = exp(fsum(log(x) for x, _ in pairs)/n)
    a = sum(row[fastest(row, control)] for _, row in sample)
    b = sum(row["Domain"] for _, row in sample)
    return (n, f"{a/2e6:.4f}", f"{b/2e6:.4f}", f"{a/b:.3f}", f"{gm:.3f}",
            f"{float(pairs[0][0]):.3f}", f"{float(pairs[-1][0]):.3f}",
            f"{wins}/{ties}/{n-wins-ties}", pairs[0][1])


def grid(columns, rows):
    yield "| " + " | ".join(columns) + " |"
    yield "| " + " | ".join(["---"]*len(columns)) + " |"
    for row in rows:
        ensure(len(row) == len(columns), "report width")
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def results(data, pin, records):
    tags = [t.validate(rec, data, pin) for rec in records]
    ensure(tuple(tags) == BUILDS, "supply 3.13 then 3.15")
    a, b = records
    ensure(t.logical(a["rows"]) == t.logical(b["rows"]), "different work across builds")
    host = a["runtime"]
    ensure(all(host[k] == b["runtime"][k] for k in ("machine", "os")), "different host types")
    costs = {tag: {key: medians(row) for key, row in rec["rows"].items()}
             for tag, rec in zip(tags, records)}
    versions = " and ".join(rec["runtime"]["python"] for rec in records)
    yield "# Finite-domain results"
    yield ""
    yield (f"CPython {versions} on {host['os']} {host['machine']}, using package commit "
           f"`{t.COMMIT}`. Each job includes setup, every result and immediate local release. "
           "The primary comparison is Domain against General on complete streams.")
    yield ""
    yield ("Ratios divide control by Domain time, so above one favors Domain. General takes "
           "the faster median of Direct and Memo. Best also includes Tailored. Ties follow this "
           "order. Both are hindsight choices. GM weights jobs equally. Sum divides matched "
           "totals. W/T/L and repeated wins use unrounded doubled medians.")
    yield ""
    for mode, heading in (("full", "Complete streams"), ("first", "Fresh one-frame streams")):
        yield "## " + heading
        yield ""
        if mode == "first":
            yield ("Each call constructs its own operation and processes only the first frame. "
                   "The one-frame header already appears in the complete streams. "
                   "Small differences can reflect measurement noise.")
            yield ""
        names = [s.name for s in SPECS if mode == "full" or s.frames > 1]
        keys = [f"{name}/{seed}/{mode}" for name in names for seed in SEEDS]
        groups = []
        for tag in tags:
            for family in ("all", "bytes", "table", "rank"):
                sample = [(key.rsplit("/", 1)[0], costs[tag][key]) for key in keys
                          if family == "all" or pin["jobs"][key]["family"] == family]
                for control in BASELINES:
                    groups.append((tag, family, control, *summary(sample, control)))
        yield from grid(("Build", "Kind", "Control", "N", "Control ms", "Domain ms",
                         "Sum ×", "GM ×", "Min ×", "Max ×", "W/T/L", "Lowest"), groups)
        for control in BASELINES:
            wins = [name for name in names if all(
                ratio(costs[tag][f"{name}/{seed}/{mode}"], control) > 1
                for tag in tags for seed in SEEDS)]
            yield (f"* Domain beat {control} on both seeds and both builds for "
                   f"{len(wins)} of {len(names)} cases" + (" including " + ", ".join(wins) if wins else "") + ".")
        yield ""
        details = []
        for key in keys:
            for tag in tags:
                cost = costs[tag][key]
                value = ratio(cost, "General")
                details.append((key.rsplit("/", 1)[0], tag, *(f"{cost[m]/2e6:.6f}" for m in METHODS),
                                fastest(cost, "Best"), *(f"{float(ratio(cost,c)):.4f}" for c in BASELINES),
                                "loss" if value < 1 else "win" if value > 1 else "tie"))
        yield "Times are in milliseconds. The last column compares Domain to General."
        yield ""
        yield from grid(("Case / seed", "Build", *METHODS, "Fastest control",
                         *(c+" ×" for c in BASELINES), "Domain"), details)

    yield "## Observed callback counts for full streams"
    yield ""
    yield ("Counts follow pipeline stage order. Both builds agreed on every frame. Tailored "
           "can bypass the pipeline. Processing an entire domain can require more callbacks "
           "than the number of positions requested. Counts alone do not measure elapsed time.")
    yield ""
    rows = []
    for spec in SPECS:
        for seed in SEEDS:
            key = f"{spec.name}/{seed}/full"
            info, work = pin["jobs"][key], a["rows"][key]["work"]
            rows.append((spec.name, seed, spec.size, info["items"], info["distinct"],
                         info["effective"], info["returned"],
                         *(" / ".join(str(sum(p)) for p in zip(*work[m])) for m in METHODS[:-1])))
    yield from grid(("Case", "Seed", "Size", "Items", "Unique", "Edits", "Returned", *METHODS[:-1]), rows)
    yield ("These are deterministic synthetic streams on one machine. "
           "[Plan](PLAN.md) · [Lock](sources.json) · [Instructions](README.md)")
    yield ""


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("files", nargs="*", type=Path, default=[r.HERE/"py313.json", r.HERE/"py315.json"])
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    data = t.jobs()
    text = "\n".join(results(data, t.locked(data), [r.read(f) for f in args.files]))
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
