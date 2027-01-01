"""Render checked comparisons by reading records and source identities only."""
import argparse
from collections import Counter
from fractions import Fraction
from pathlib import Path
from statistics import geometric_mean
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d
from app_trials import need

VERSIONS = ("3.13", "3.15")
GROUPS = {name: (name,) for name in d.METHODS[:-1]}
GROUPS.update(Python=d.METHODS[:5], Native=("Rebuild", "Order"), All=d.METHODS[:-1])


def table(titles, rows):
    yield "| " + " | ".join(titles) + " |"
    yield "| " + " | ".join(["---"]*len(titles)) + " |"
    for row in rows:
        need(len(row) == len(titles), "column count")
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def times(job, index):
    """Doubled median of the eight readings for each method at one cost boundary."""
    result = {}
    for name in d.METHODS:
        samples = sorted(row[order.index(name)][index] for order, row in zip(job["order"][1:], job["ns"]))
        result[name] = samples[3] + samples[4]
    return result


def baseline(cost, group):
    return min(GROUPS[group], key=cost.get)


def ratio(cost, group="All"):
    return Fraction(cost[baseline(cost, group)], cost["Front"])


def stats(items, group):
    if not items:
        return (0, *["—"]*7)
    ratios = [ratio(row, group) for row in items]
    left = sum(row[baseline(row, group)] for row in items)
    right = sum(row["Front"] for row in items)
    wins = sum(x > 1 for x in ratios)
    ties = sum(x == 1 for x in ratios)
    return (len(items), f"{left/2e6:.3f}", f"{right/2e6:.3f}", f"{left/right:.3f}",
            f"{geometric_mean(ratios):.3f}", f"{float(min(ratios)):.3f}", f"{float(max(ratios)):.3f}",
            f"{wins}/{ties}/{len(items)-wins-ties}")


def paired(panel, data):
    good, bad, costs = [], {}, {}
    for code in d.CODES[panel]:
        rows = [data[tag]["entries"][code] for tag in VERSIONS]
        notes = [tag+" "+d.status(code, row) for tag, row in zip(VERSIONS, rows) if row["status"] != "ok"]
        if not notes and d.wire(d.logical(rows[0])) != d.wire(d.logical(rows[1])):
            notes.append("Different inputs, outputs or labels across builds")
        if notes:
            bad[code] = " / ".join(notes)
            continue
        good.append(code)
        for tag, row in zip(VERSIONS, rows):
            for seed in d.SEEDS[panel]:
                job = row["jobs"][str(seed)]
                for field, boundary in enumerate(("Full", "First")):
                    costs[code, tag, seed, boundary] = times(job, field)
    return good, bad, costs


def decisions(panel, code, costs, group, boundary="Full"):
    ratios = [ratio(costs[code, tag, seed, boundary], group)
              for tag in VERSIONS for seed in d.SEEDS[panel]]
    strict = min(ratios) > 1
    large = strict and min(ratios[0]*ratios[1], ratios[2]*ratios[3]) >= 4
    return ratios, strict, large


def panel_report(panel, data):
    good, bad, costs = paired(panel, data)
    tag = "Fresh confirmation" if panel == "fresh" else "Known applications"
    population = len(d.CODES[panel])
    all_results = [decisions(panel, code, costs, "All") for code in good]
    yield "## " + tag
    yield ""
    yield (f"Both builds have matching evidence for **{len(good)} of {population}** applications, "
           f"{2*len(good)} jobs per build. Front beats every control on all four Full jobs for "
           f"**{sum(x[1] for x in all_results)}** applications. "
           f"**{sum(x[2] for x in all_results)}** also reach at least 2× geometric mean "
           "on each build.")
    yield ""
    yield "### Wins on both seeds and both builds"
    yield ""
    summary = []
    for group in ("TopK", "Special", "Python", "Rebuild", "Order", "Native", "All"):
        values = [decisions(panel, c, costs, group) for c in good]
        first = [decisions(panel, c, costs, group, "First") for c in good]
        summary.append((group, len(good), sum(x[1] for x in values),
                        sum(x[2] for x in values), sum(x[1] for x in first)))
    yield from table(("Control", "Eligible", "Full wins", "Full wins and GM ≥2 each", "First wins"),
                     summary)
    headings = ("N", "Control ms", "Front ms", "Sum ×", "GM ×", "Min ×", "Max ×", "W/T/L")
    for tag in VERSIONS:
        yield "### CPython " + data[tag]["runtime"]["python"]
        yield ""
        setup = data[tag]["setup"]
        yield (f"One build took {setup['build_ns']/1e6:.3f} ms and loading the shared library "
               f"took {setup['load_ns']/1e6:.3f} ms. These process-level observations are separate "
               "from the per-stream intervals.")
        yield ""
        rows = []
        for boundary in ("Full", "First"):
            pool = [costs[c, tag, s, boundary] for c in good for s in d.SEEDS[panel]]
            for group in GROUPS:
                rows.append((boundary, group, *stats(pool, group)))
        yield from table(("Cost", "Control", *headings), rows)
    yield "### Update density and ranking width"
    yield ""
    yield ("These descriptive splits compare Full with All. Sparse means replacement pairs total "
           "at most 1% of positions across all requests, including no-op writes. Small means "
           "the answer contains at most one tenth of all IDs. All groups remain in the main comparison.")
    yield ""
    counts, subsets = [], []
    for tag in VERSIONS:
        jobs = {(c, s): costs[c, tag, s, "Full"] for c in good for s in d.SEEDS[panel]}
        ids = {}
        for code, seed in jobs:
            job = data[tag]["entries"][code]["jobs"][str(seed)]
            ids[code, seed] = (100*job["updates"] <= job["n"]*job["requests"], 10*job["k"] <= job["n"])
        for sparse in (True, False):
            for small in (True, False):
                pool = [jobs[k] for k, flags in ids.items() if flags == (sparse, small)]
                subsets.append((tag, "sparse" if sparse else "other", "small" if small else "wide",
                                *stats(pool, "All")))
        if jobs:
            tally = Counter(baseline(row, "All") for row in jobs.values())
            worst = min(jobs, key=lambda k: ratio(jobs[k]))
            counts.append((tag, *(tally[m] for m in GROUPS["All"]), f"{worst[0]}/{worst[1]}",
                           baseline(jobs[worst], "All")))
    yield from table(("Build", "Updates", "Answer", *headings), subsets)
    yield "Full jobs by fastest alternative, with ties resolved in column order and the worst All ratio identified."
    yield ""
    yield from table(("Build", *GROUPS["All"], "Worst job", "Control"), counts)
    yield "### Full ratios by application"
    yield ""
    yield ("The first two columns of ratios show the geometric mean against Native on each build. "
           f"All a and b give individual ratios against All at seeds {d.SEEDS[panel][0]} "
           f"and {d.SEEDS[panel][1]} respectively.")
    yield ""
    rows = []
    for code, (values, _, _) in zip(good, all_results):
        native = decisions(panel, code, costs, "Native")[0]
        label = data[VERSIONS[0]]["entries"][code]["label"]
        link = ("../" if panel == "known" else "") + code + "/workload.py"
        rows.append((f"[{code}]({link})", label, f"{geometric_mean(native[:2]):.4f}",
                     f"{geometric_mean(native[2:]):.4f}", *(f"{float(x):.4f}" for x in values)))
    yield from table(("Code", "Application", "Native 3.13", "Native 3.15", "All 3.13 a",
                      "All 3.13 b", "All 3.15 a", "All 3.15 b"), rows)
    yield "### Missing and failed applications"
    yield ""
    if bad:
        yield from table(("Code", "Reason"), bad.items())
    else:
        yield "All assigned applications have matching complete records."
        yield ""


def render(paths, held, expected=None):
    incoming = [d.read(path) for path in paths]
    if expected is not None:
        need([(blob["record"]["panel"], blob["record"]["runtime"]["python"].rsplit(".", 1)[0])
              for blob in incoming] == expected, "panel or build differs from filename")
    fresh = any(blob["record"]["panel"] == "fresh" for blob in incoming)
    frozen = d.locked(held, fresh)
    panels = {}
    for blob in incoming:
        record = d.verify(blob, frozen)
        panel = panels.setdefault(record["panel"], {})
        tag = record["runtime"]["python"].rsplit(".", 1)[0]
        need(tag not in panel, "duplicate build")
        panel[tag] = record
    need(panels and all(set(x) == set(VERSIONS) for x in panels.values()), "paired builds")
    lines = [
        "# Checked TopK on complete online streams", "",
        "Front was fixed before measuring either panel. Each ratio divides a control median "
        "by Front on the same job. Above 1 favors Front. Python takes the fastest per-job "
        "median of Sort, Heap, AP, Special and TopK. Native takes the faster of Rebuild and "
        "Order with the same compiled interface. All takes the lowest median among all seven "
        "alternatives. Each grouped control uses hindsight, independently for First and Full.", "",
        "First spans construction through the first stored answer. Full includes every "
        "answer and engine release. Both include input validation. Each statistic uses eight "
        "balanced calls after a warmup. Times sum matched medians. Sum × divides those sums. "
        "GM weights individual jobs equally. W/T/L counts Front wins, ties and losses before "
        "rounding. A four-job win requires a strict win on both seeds and builds.", "",
    ]
    for panel in ("fresh", "known"):
        if panel in panels:
            lines.extend(panel_report(panel, panels[panel]))
    lines += ["[Plan](PLAN.md) · [Freeze](freeze.json) · Darwin arm64", "",
              "Known applications inform development. Only the fresh assignments check transfer. "
              "The streams are synthetic, two seeds repeat each design and both interpreters "
              "use the same machine. Comparisons to Python combine implementation and algorithm changes. "
              "The Native comparison holds the language and checked interface fixed.", ""]
    return "\n".join(lines).encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("files", type=Path, nargs="*")
    parser.add_argument("--panel", choices=tuple(d.CODES))
    parser.add_argument("--held-directory", type=Path, default=d.HERE)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    if not __debug__ or (args.files and args.panel):
        parser.error("use checks and either positional inputs or --panel")
    panels = (args.panel,) if args.panel else tuple(d.CODES)
    files = args.files or [d.HERE / f"{panel}-{build}.json" for panel in panels for build in ("313", "315")]
    expected = None if args.files else [(panel, tag) for panel in panels for tag in VERSIONS]
    result = render(files, args.held_directory, expected)
    if args.check:
        need(result == args.check.read_bytes(), "different report")
        print("Report matches")
    else:
        sys.stdout.buffer.write(result)


if __name__ == "__main__":
    main()
