"""Render a paired Markdown report from two complete, verified nine-part recordings."""
import argparse
from collections import Counter
from fractions import Fraction
from math import exp, fsum, log, sqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evidence as e
import trial as t
from trial import o, s, need

GROUPS = {method: (method,) for method in t.METHODS}
GROUPS.update(General=("Direct", "Frame", "Across"), Best=("Direct", "Frame", "Across", "Special", "Integrated"))
COMPARISONS = ("Direct", "Across", "General", "Integrated", "Best")
GATES = ("Ordinary", "Robust", "Large", "Strict")
BUILDS = ("3.13", "3.15")


def medians(job):
    """Return the doubled medians, looking up each method in the actual round order."""
    result = {}
    for name in t.METHODS:
        samples = sorted(times[order.index(name)]
                         for times, order in zip(job["ns"][1:], job["order"][1:], strict=True))
        result[name] = samples[4] + samples[5]
    return result


def fastest(row, control):
    return min(GROUPS[control], key=row.__getitem__)


def ratio(row, method, control):
    return Fraction(row[fastest(row, control)], row[method])


def decisions(costs, code, method, control):
    def two(tag, traffic):
        return [ratio(costs[code, tag, seed, traffic], method, control) for seed in t.SEEDS]

    ordinary = [two(tag, "ordinary") for tag in BUILDS]
    adverse = [two(tag, "adverse") for tag in BUILDS]
    product = min(x*y for x, y in ordinary)
    low = min(map(min, ordinary))
    bad = min(map(min, adverse))
    wins = low > 1
    robust = wins and bad >= Fraction(1, 2)
    return dict(Ordinary=wins, Robust=robust, Large=robust and product >= 4,
                Strict=wins and bad > 1, product=product, bad_product=min(x*y for x, y in adverse),
                low=low, bad=bad)


def grid(headings, rows):
    yield "| " + " | ".join(headings) + " |"
    yield "| " + " | ".join(["---"]*len(headings)) + " |"
    for row in rows:
        need(len(row) == len(headings), "report column count")
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def pair(records):
    frames = [e.flatten(record) for record in records]
    costs, good, excluded = {}, [], []
    for code in o.CODES:
        rows = [entries[code] for entries in frames]
        if any(row["status"] != "ok" for row in rows):
            reason = " / ".join(tag+" "+s.description(code, row)
                                 for tag, row in zip(BUILDS, rows) if row["status"] != "ok")
            excluded.append((code, o.FAMILY[code], reason))
        elif s.wire(e.logical(rows[0])) != s.wire(e.logical(rows[1])):
            excluded.append((code, o.FAMILY[code], "Cross-build identity or work mismatch"))
        else:
            good.append(code)
            for tag, row in zip(BUILDS, rows):
                for seed in t.SEEDS:
                    for traffic in o.KINDS:
                        costs[code, tag, seed, traffic] = medians(row["jobs"][f"{seed}/{traffic}"])
    return frames[0], costs, good, excluded


def summary(items, method, control):
    ratios = [ratio(row, method, control) for _, row in items]
    left = sum(row[fastest(row, control)] for _, row in items)
    right = sum(row[method] for _, row in items)
    wins, ties = sum(r > 1 for r in ratios), ratios.count(1)
    gm = exp(fsum(log(r) for r in ratios)/len(ratios))
    return (len(items), f"{left/2e6:.4f}", f"{right/2e6:.4f}", f"{left/right:.3f}", f"{gm:.3f}",
            f"{float(min(ratios)):.3f}", f"{float(max(ratios)):.3f}",
            f"{wins}/{ties}/{len(items)-wins-ties}", items[ratios.index(min(ratios))][0])


def comparisons(costs, good):
    families = {"All": good, **{f: [c for c in good if o.FAMILY[c] == f] for f in o.FAMILIES}}
    for traffic in o.KINDS:
        yield "## " + traffic.title() + " traffic"
        yield ""
        rows = []
        for tag in BUILDS:
            for family, codes in families.items():
                if not codes:
                    continue
                sample = [(f"{code}/{seed}", costs[code, tag, seed, traffic])
                          for code in codes for seed in t.SEEDS]
                for method in ("Native", "Portable", "Forced", "Native0", "Portable0"):
                    controls = COMPARISONS
                    if method == "Native":
                        controls += ("Portable", "Forced", "Native0", "Frame", "Special")
                    if method == "Portable":
                        controls += ("Portable0",)
                    for control in controls:
                        rows.append((tag, family, method, control, *summary(sample, method, control)))
        yield from grid(("Build", "Family", "Method", "Control", "N", "Control ms", "Method ms",
                         "Sum ×", "GM ×", "Min ×", "Max ×", "W/T/L", "Lowest job"), rows)


def repeated(costs, good):
    yield "## Repeated application wins"
    yield ""
    yield ("Ordinary requires all four ordinary wins across both seeds and builds. Robust adds an "
           "adverse floor of 0.5× per job. Large also requires at least 2× ordinary GM per build. "
           "Strict requires all eight wins. Counts overlap and use exact integer comparisons.")
    yield ""
    rows = []
    for method in ("Native", "Portable", "Forced", "Native0", "Portable0"):
        for control in COMPARISONS:
            scores = [decisions(costs, code, method, control) for code in good]
            rows.append((method, control, len(scores), *(sum(x[k] for x in scores) for k in GATES)))
    yield from grid(("Method", "Control", "Paired", *GATES), rows)


def programs(entries, costs, good):
    yield "## Each paired application"
    yield ""
    yield ("Each control column gives the lower of the two build GMs for ordinary traffic, then "
           "the lower GM for adverse traffic, then the overlapping O, R, L, S gates above. "
           "The last two columns give the lowest single-job ratio against Best. "
           "Rows follow assignment order.")
    yield ""
    rows = []
    for code in good:
        for method in ("Native", "Portable", "Forced", "Native0", "Portable0"):
            cells = []
            for control in COMPARISONS:
                d = decisions(costs, code, method, control)
                flags = "".join(k[0] for k in GATES if d[k]) or "—"
                cells.append(f"{sqrt(d['product']):.3f} / {sqrt(d['bad_product']):.3f} {flags}")
            rows.append((f"[{code}](../{code}/workload.py)", o.FAMILY[code], entries[code]["label"],
                         method, *cells, f"{float(d['low']):.4f}", f"{float(d['bad']):.4f}"))
    yield from grid(("Slot", "Family", "Application", "Method", *COMPARISONS,
                     "Ord min ×", "Adv min ×"), rows)


def work(entries, good):
    yield "## Work outside the timer"
    yield ""
    yield ("The oracle independently evaluated every position. A separate pass counted callback "
           "invocations. For each accelerator an instrumented pass also had to match the original "
           "per-frame telemetry. The two builds agreed on these paired rows. Special has no "
           "requirement to call either function. A lower count alone does not establish a time saving.")
    yield ""
    rows = []
    for family in o.FAMILIES:
        for traffic in o.KINDS:
            jobs = [entries[code]["jobs"][f"{seed}/{traffic}"] for code in good
                    if o.FAMILY[code] == family for seed in t.SEEDS]
            if not jobs:
                continue
            for method in t.COUNTED:
                sample = [job["work"][method] for job in jobs]
                routes = Counter()
                for rec in sample:
                    routes.update(rec.get("strategies", {}))
                rows.append((family, traffic, method, sum(j["info"]["inputs"] for j in jobs),
                             sum(x["evaluations"] for x in sample), sum(x["downstream"] for x in sample),
                             *(routes[k] if routes else "—" for k in s.STRATEGIES)))
    yield from grid(("Family", "Traffic", "Method", "Items", "Score", "Post", *s.STRATEGIES), rows)


def startup(records):
    yield "## Process setup"
    yield ""
    yield ("Values in milliseconds cover one build per process followed by the configuration "
           "calls in column order. Native, Native0 and Forced each include loading the same "
           "explicit binary. Later calls can benefit from the operating system cache. "
           "These costs are separate from the stream medians.")
    yield ""
    rows = []
    for data in records:
        for block in data["blocks"]:
            setup = block["setup"]
            rows.append((data["runtime"]["python"], block["part"], f"{setup['build_ns']/1e6:.3f}",
                         *(f"{setup['config_ns'][m]/1e6:.6f}" for m in t.RECIPES)))
    yield from grid(("Build", "Chunk", "Compile", *t.RECIPES), rows)


def details(costs):
    yield "## Whole-job medians"
    yield ""
    yield ("Each method column gives milliseconds. The last columns identify the fastest control "
           "and show the ratio against Native. The loss flag uses unrounded durations.")
    yield ""
    rows = []
    for (code, tag, seed, traffic), sample in costs.items():
        rate = ratio(sample, "Native", "Best")
        rows.append((code, tag, seed, traffic, *(f"{sample[name]/2e6:.5f}" for name in t.METHODS),
                     fastest(sample, "General"), fastest(sample, "Best"), f"{float(rate):.4f}",
                     "loss" if rate < 1 else "tie" if rate == 1 else "win"))
    yield from grid(("Slot", "Build", "Seed", "Traffic", *t.METHODS, "General", "Best",
                     "Best / Native", "Native"), rows)


def report(records):
    entries, costs, good, excluded = pair(records)
    first = records[0]["runtime"]
    versions = " and ".join(data["runtime"]["python"] for data in records)
    yield "# Integer programs on previously published applications"
    yield ""
    yield (f"**{len(good)} of 99** applications have complete, matched evidence for CPython "
           f"{versions} on {first['os']} {first['machine']}. The two seeds are {t.SEEDS[0]} "
           f"and {t.SEEDS[1]}. The application classes and generators were already public. "
           "The new inputs test repeatability within those classes.")
    yield ""
    yield ("The primary comparison uses Native against Best on ordinary traffic. "
           "Direct recomputes each position, Frame shares equal keys within a frame, Across has "
           "unbounded per-stream reuse and Special is application-specific. Integrated uses the "
           "original v0.17.0 composed recipe. General takes the fastest median of Direct, Frame "
           "and Across. Best also includes Special and Integrated. These are per-job hindsight "
           "choices with ties resolved in that order.")
    yield ""
    yield ("Portable and Native use the integer API with automatic strategy and capacity 4,096. "
           "Portable0 and Native0 use direct strategy and capacity zero. Forced requests native "
           "reuse at 4,096. Native and Forced can take the same route. "
           "All timings include stream construction, conversions, every reply and immediate "
           "local release. Each median uses ten balanced passes after a discarded warm-up.")
    yield ""
    yield ("Ratios divide control time by method time. Above one favors the method. "
           "N counts jobs, Sum × divides sums of matched medians and GM × weights jobs equally. "
           "W/T/L gives strict wins, ties and losses before rounding. Repeated seeds on one "
           "machine do not establish gains on arbitrary software.")
    yield ""
    if excluded:
        yield "## Unpaired applications"
        yield ""
        yield from grid(("Slot", "Family", "Reason"), excluded)
    if good:
        yield from repeated(costs, good)
        yield from comparisons(costs, good)
        yield from work(entries, good)
        yield from programs(entries, costs, good)
    yield from startup(records)
    if good:
        yield from details(costs)
    yield ("[Plan](PLAN.md) · [Sources](sources.json) · [Input and answer identities](eligibility.json)")
    yield ""


def render(paths):
    need(len(paths) == 2, "supply the joined 3.13 and 3.15 files")
    admission = e.registration(t.locked())
    data = [s.read(path) for path in paths]
    need(tuple(e.validate(d, admission) for d in data) == BUILDS and
         all(len(d["blocks"]) == t.PARTS for d in data), "need both complete builds in order")
    need(all(data[0]["runtime"][k] == data[1]["runtime"][k] for k in ("os", "machine")),
         "host types differ")
    return "\n".join(report(data))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("paths", type=Path, nargs="*", default=[t.HERE/"py313.json", t.HERE/"py315.json"])
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    text = render(args.paths)
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
    else:
        sys.stdout.write(text)
