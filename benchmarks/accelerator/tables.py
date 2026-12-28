"""Paired job comparisons, end-to-end decisions and separate work diagnostics."""
import argparse
from collections import Counter
from fractions import Fraction
from pathlib import Path
from statistics import geometric_mean
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import controls as c
import driver as d
import oracle as o
import records as r
import study as s
from oracle import need

BUILDS = ("3.13", "3.15")
GROUPS = {name: (name,) for name in c.METHODS[:-1]}
GROUPS.update(General=c.METHODS[:3], Best=c.METHODS[:-1])


def grid(header, rows):
    yield "| " + " | ".join(header) + " |"
    yield "| " + " | ".join(["---"]*len(header)) + " |"
    for row in rows:
        need(len(row) == len(header), "column count")
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def medians(job):
    """Twice each median, aligned by the measured execution order."""
    cost = {}
    for name in c.METHODS:
        sample = sorted(row[order.index(name)] for row, order in zip(job["ns"], job["order"][1:]))
        cost[name] = sample[4]+sample[5]
    return cost


def pair(records):
    good, issues, costs = [], {}, {}
    for code in o.CODES:
        a, b = (records[tag]["entries"][code] for tag in BUILDS)
        if a["status"] != "ok" or b["status"] != "ok":
            notes = [tag+" "+s.description(code, entry) for tag, entry in zip(BUILDS, (a, b))
                     if entry["status"] != "ok"]
            issues[code] = " / ".join(notes)
        elif s.wire(r.logical(a)) != s.wire(r.logical(b)):
            issues[code] = "Input, label, answer or diagnostic disagreement"
        else:
            good.append(code)
            for tag, data in zip(BUILDS, (a, b)):
                for seed in s.SEEDS:
                    for kind in o.KINDS:
                        costs[code, tag, seed, kind] = medians(data["jobs"][f"{seed}/{kind}"])
    return good, issues, costs


def fastest(row, group):
    return min(GROUPS[group], key=row.get)


def ratio(row, group):
    return Fraction(row[fastest(row, group)], row["Integrated"])


def decisions(code, costs, group):
    products, normal, adverse = [], [], []
    for tag in BUILDS:
        x, y = (ratio(costs[code, tag, seed, "ordinary"], group) for seed in s.SEEDS)
        products.append(x*y)
        normal.extend((x, y))
        adverse.extend(ratio(costs[code, tag, seed, "adverse"], group) for seed in s.SEEDS)
    wins = min(normal) > 1
    robust = wins and min(adverse) >= Fraction(1, 2)
    return dict(steady=wins, robust=robust, large=robust and min(products) >= 4,
                strict=wins and min(adverse) > 1, product=min(products),
                ordinary=min(normal), adverse=min(adverse))


def summary(rows, group):
    if not rows:
        return (0, *["—"]*7)
    rates = [ratio(row, group) for row in rows]
    left = sum(row[fastest(row, group)] for row in rows)
    right = sum(row["Integrated"] for row in rows)
    wins, ties = sum(x > 1 for x in rates), sum(x == 1 for x in rates)
    return (len(rows), f"{left/2e6:.3f}", f"{right/2e6:.3f}", f"{left/right:.3f}",
            f"{geometric_mean(rates):.3f}", f"{float(min(rates)):.3f}", f"{float(max(rates)):.3f}",
            f"{wins}/{ties}/{len(rows)-wins-ties}")


def pool(codes, costs, tag, kind):
    return [costs[code, tag, seed, kind] for code in codes for seed in s.SEEDS]


def overview(good, costs):
    yield "## Repeated wins"
    yield ""
    yield ("Ordinary requires a strict win on both ordinary seeds and both builds. Robust adds "
           "an adverse floor of 0.5× on each job. Large adds an ordinary two-seed geometric mean "
           "of at least 2× on each build. Strict requires wins on all eight jobs. Counts overlap. "
           "Each column uses the same complete applications.")
    yield ""
    rows = []
    for group in GROUPS:
        outcomes = [decisions(code, costs, group) for code in good]
        rows.append((group, len(good), *(sum(x[key] for x in outcomes)
                                         for key in ("steady", "robust", "large", "strict"))))
    yield from grid(("Control", "Complete", "Ordinary", "Robust", "Large", "Strict"), rows)
    headings = ("N", "Control ms", "Integrated ms", "Sum ×", "GM ×", "Min ×", "Max ×", "W/T/L")
    for kind in o.KINDS:
        yield "## " + kind.title() + " streams"
        yield ""
        yield from grid(("Build", "Control", *headings),
                        ((tag, group, *summary(pool(good, costs, tag, kind), group))
                         for tag in BUILDS for group in GROUPS))
        yield from grid(("Build", "Family", "Control", *headings),
                        ((tag, family, group, *summary(pool([code for code in good if o.FAMILY[code] == family],
                                                           costs, tag, kind), group))
                         for tag in BUILDS for family in o.FAMILIES for group in ("General", "Best")))
    yield "## Which alternative set the baseline?"
    yield ""
    yield ("Count each source of the Best comparison, resolving ties by column order. "
           "The final columns identify the smallest Best ratio in each row.")
    yield ""
    rows = []
    for tag in BUILDS:
        for kind in o.KINDS:
            items = {(code, seed): costs[code, tag, seed, kind] for code in good for seed in s.SEEDS}
            if items:
                counts = Counter(fastest(row, "Best") for row in items.values())
                key = min(items, key=lambda k: ratio(items[k], "Best"))
                rows.append((tag, kind, *(counts[x] for x in GROUPS["Best"]),
                             f"{key[0]}/{key[1]}", fastest(items[key], "Best")))
    yield from grid(("Build", "Traffic", *GROUPS["Best"], "Lowest job", "Control"), rows)


def diagnostic(data, good):
    yield "## Work outside the timer"
    yield ""
    yield ("A separate pass counted score and post calls. Work matched across builds and appears "
           "once per input. The direct method calls each stage once per requested position. "
           "Frame calls each stage once per distinct item in the frame. The last four columns "
           "separate the two stages for Across and Integrated. The application specialist "
           "has no callback requirement. Counts exclude cache operations, ordering and output work.")
    yield ""
    rows, strategies = [], []
    for family in o.FAMILIES:
        for kind in o.KINDS:
            sample = [data["entries"][code]["jobs"][f"{seed}/{kind}"]
                      for code in good if o.FAMILY[code] == family for seed in s.SEEDS]
            totals = [sum(job["work"][method][field] for job in sample)
                      for method, field in (("Direct", "evaluations"), ("Frame", "evaluations"),
                                            ("Across", "evaluations"), ("Across", "downstream"),
                                            ("Integrated", "evaluations"), ("Integrated", "downstream"))]
            rows.append((family, kind, len(sample), *totals))
            counts = Counter()
            for job in sample:
                counts.update(job["work"]["Integrated"]["strategies"])
            strategies.append((family, kind, sum(counts.values()), *(counts[x] for x in s.STRATEGIES)))
    yield from grid(("Family", "Traffic", "Jobs", "Direct each", "Frame each", "Across score",
                     "Across post", "Integrated score", "Integrated post"), rows)
    yield "Integrated strategy counts use one observation after each frame."
    yield ""
    yield from grid(("Family", "Traffic", "Frames", *s.STRATEGIES), strategies)


def details(good, costs, data, scores):
    yield "## Complete applications"
    yield ""
    yield ("The first three ratio columns show the lower ordinary geometric mean across builds "
           "for each comparator. Remaining minima use Best across both seeds and builds. "
           "Order is descending by the weaker ordinary Best product, then the worst adverse "
           "ratio and original assignment order. A Large application may also be Strict.")
    yield ""
    rows = []
    for code in sorted(good, key=lambda k: (scores[k]["product"], scores[k]["adverse"]), reverse=True):
        result = scores[code]
        description = (["Large"] if result["large"] else [])
        if result["strict"]:
            description.append("Strict")
        elif not description:
            description.append("Robust" if result["robust"] else "Ordinary" if result["steady"] else "—")
        rates = [f"{float(decisions(code, costs, group)['product'])**0.5:.4f}"
                 for group in ("Direct", "General", "Best")]
        name = data["entries"][code]["label"]
        rows.append((f"[{code}]({code}/workload.py)", o.FAMILY[code], name, " ".join(description),
                     *rates, f"{float(result['ordinary']):.4f}", f"{float(result['adverse']):.4f}"))
    yield from grid(("Slot", "Family", "Application", "Gate", "Direct ×", "General ×", "Best ×",
                     "Ord min ×", "Adv min ×"), rows)


def report(records, paths):
    good, issues, costs = pair(records)
    data = records[BUILDS[0]]
    scores = {code: decisions(code, costs, "Best") for code in good}
    large = sum(row["large"] for row in scores.values())
    robust = sum(row["robust"] for row in scores.values())
    yield "# One accelerator on complete online streams"
    yield ""
    yield (f"**{len(good)} of {len(o.CODES)}** assigned applications have matching complete evidence. "
           f"Against the fastest alternative, **{robust}** pass the Robust gate and **{large}** "
           "also pass the Large gate on both builds.")
    yield ""
    yield ("Direct recomputes each answer. Frame shares equal items in one frame. Across has an "
           "unbounded per-stream cache and a reverse index for field changes. Special is each "
           "application's own implementation. Integrated uses the same automatic accelerator "
           "recipe throughout. General takes the fastest median of Direct, Frame and Across. "
           "Best also includes Special. Both use hindsight independently for each stream.")
    yield ""
    yield ("Ratios divide the control median by Integrated. Above 1 favors Integrated. Each call "
           "starts with the full immutable input and includes setup, all frames and immediate "
           "release. Each median uses ten balanced calls after warmup. Times sum matched medians. "
           "Sum × divides those sums. GM weights streams equally. W/T/L counts Integrated wins, "
           "ties and losses before rounding. N counts streams on that build.")
    yield ""
    yield from overview(good, costs)
    yield from diagnostic(data, good)
    yield from details(good, costs, data, scores)
    yield "## Incomplete applications"
    yield ""
    if issues:
        yield from grid(("Slot", "Family", "Reason"), ((code, o.FAMILY[code], text)
                                                       for code, text in issues.items()))
    else:
        yield "All assigned applications have complete paired evidence."
        yield ""
    yield ("[Plan](PLAN.md) · [Freeze](sources.json) · [Admission](eligibility.json) · "
           + " · ".join(f"[CPython {records[tag]['runtime']['python']}]({path})"
                         for tag, path in zip(BUILDS, paths)))
    yield ""
    yield ("The seeds are " + " and ".join(map(str, s.SEEDS)) + ". The two streams per seed "
           "share an application, and the same machine runs both interpreters. Synthetic programs "
           "and repeated seeds cannot establish gains on arbitrary real software. The strongest "
           "controls can spend more memory and can rely on valid input. Timings include the public "
           "accelerator's internal checks.")


def render(paths, base):
    frozen = s.locked(base)
    checked = d.registration(frozen)
    records, links = {}, []
    need(len(paths) == 2, "supply complete 3.13 and 3.15 files")
    for tag, path in zip(BUILDS, paths):
        data = s.read(path)
        need(r.validate(data, checked) == tag and data["batch"] == "1/1", "expected complete paired files")
        records[tag] = data
        name = path.name
        need(name and all(v.isalnum() or v in "-_." for v in name), "simple record filename")
        links.append(name)
    need(set(records[BUILDS[0]]["parts"]) == set(records[BUILDS[1]]["parts"]),
         "different interpreter partitions")
    return ("\n".join(report(records, links))+"\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="*")
    parser.add_argument("--check", type=Path)
    parser.add_argument("--held-directory", type=Path, default=s.HERE)
    args = parser.parse_args()
    need(__debug__, "checks required")
    data = render(args.files or [s.HERE/"py313.json", s.HERE/"py315.json"], args.held_directory)
    if args.check:
        need(data == args.check.read_bytes(), "report differs")
        print("Report matches")
    else:
        sys.stdout.buffer.write(data)


if __name__ == "__main__":
    main()
