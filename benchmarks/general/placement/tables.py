"""Exact paired qualification and descriptive matched comparisons for first fit."""
import argparse
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
import re
from statistics import geometric_mean
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as t
from trial import need

BUILDS = ("3.13", "3.15")
GROUPS = {c: (c,) for c in t.CONTROLS}
GROUPS["Prior"] = t.CONTROLS[:-1]
GROUPS["Fastest"] = t.CONTROLS


def combine(frozen, files):
    records, hosts, splits = {}, {}, {}
    for file in files:
        data = t.verify(t.read(file), frozen)
        env = data["runtime"]
        tag = t.version(env)
        denominator = data["batch"].split("/")[1]
        need(hosts.setdefault(tag, env) == env and splits.setdefault(tag, denominator) == denominator,
             "mixed builds or partitions")
        for code in data["sequence"]:
            need((tag, code) not in records, "duplicate slot " + code + "/" + tag)
            records[tag, code] = data["programs"][code]
    return records, hosts


def paired(records, seeds):
    """Require all six methods and the same task on both builds for every paired job."""
    jobs, labels, issues = {}, {}, []
    for code in t.CODES:
        entries = []
        for tag in BUILDS:
            item = records.get((tag, code), {"error": "recording-missing"})
            issues.extend((code, tag, s) for s in t.problems(item))
            entries.append(item)
            if "label" in item:
                labels.setdefault(code, item["label"])
        if any("jobs" not in v for v in entries):
            continue
        if entries[0]["label"] != entries[1]["label"]:
            issues.append((code, "both", "label disagreement"))
            continue
        for kind in t.KINDS:
            for seed in seeds:
                key = f"{code}/{kind}/{seed}"
                rows = [item["jobs"][key] for item in entries]
                if any("error" in row or row["errors"] for row in rows):
                    continue
                a, b = ({k: v for k, v in row.items() if k != "ns"} for row in rows)
                if t.wire(a) != t.wire(b):
                    issues.append((code, "both", key + " evidence disagreement"))
                    continue
                for tag, row in zip(BUILDS, rows):
                    costs = {}
                    for method in t.METHODS:
                        readings = sorted(row["ns"][method][1:])
                        costs[method] = readings[5] + readings[6]
                    jobs[tag, code, kind, seed] = (costs, row["work"])
    return jobs, labels, issues


def compare(cost, group="Fastest"):
    best = min(GROUPS[group], key=cost.get)
    return Fraction(cost[best], cost["AH"]), best


@dataclass(frozen=True)
class Score:
    ordinary: Fraction
    minimum: Fraction
    adverse: Fraction
    flags: tuple
    active: int

    @property
    def major(self):
        return not any(self.flags)

    @property
    def robust(self):
        return self.minimum > 1 and self.adverse >= Fraction(1, 2)

    @property
    def strict(self):
        return self.minimum > 1 and self.adverse > 1


def classify(jobs, seeds):
    scores = {}
    for code in t.CODES:
        if not all((tag, code, kind, seed) in jobs
                   for tag in BUILDS for kind in t.KINDS for seed in seeds):
            continue
        products, minima, adverse, failed = [], [], [], []
        for tag in BUILDS:
            oa, ob = (jobs[tag, code, "ordinary", s][0] for s in seeds)
            aa, ab = (jobs[tag, code, "adverse", s][0] for s in seeds)
            x, a = compare(oa)
            y, b = compare(ob)
            low = min(compare(aa)[0], compare(ab)[0])
            products.append(x*y)
            minima.append(min(x, y))
            adverse.append(low)
            tests = dict(G=x*y >= 4, W=min(x, y) > 1, A=low >= Fraction(1, 2),
                         D=oa[a] + ob[b] >= 200_000)
            failed.append("".join(name for name, ok in tests.items() if not ok))
        active = sum(jobs["3.13", code, "ordinary", s][1]["changes"] > 0 for s in seeds)
        scores[code] = Score(min(products), min(minima), min(adverse), tuple(failed), active)
    return scores


def ranking(scores):
    return sorted((c for c in t.CODES if c in scores),
                  key=lambda c: (scores[c].ordinary, scores[c].adverse), reverse=True)


def table(titles, rows):
    yield "| " + " | ".join(titles) + " |"
    yield "| " + " | ".join(["---"]*len(titles)) + " |"
    for row in rows:
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def observations(jobs, tag, kind, active=None):
    return [(f"{c}/{s}", cost, work) for (v, c, k, s), (cost, work) in jobs.items()
            if v == tag and k == kind and (active is None or bool(work["changes"]) == active)]


def stats(pool, group):
    if not pool:
        return 0, *(["—"] * 7)
    rates, left, right = [], 0, 0
    for _, cost, _ in pool:
        value, method = compare(cost, group)
        rates.append(value)
        left += cost[method]
        right += cost["AH"]
    wins, ties = sum(x > 1 for x in rates), sum(x == 1 for x in rates)
    return (len(pool), f"{left/2e6:.3f}", f"{right/2e6:.3f}", f"{left/right:.3f}",
            f"{geometric_mean(rates):.3f}", f"{float(min(rates)):.3f}",
            f"{float(max(rates)):.3f}", f"{wins}/{ties}/{len(rates)-wins-ties}")


def summaries(jobs):
    for kind in t.KINDS:
        yield f"### {kind.title()} jobs"
        yield ""
        rows = []
        for tag in BUILDS:
            pool = observations(jobs, tag, kind)
            for group in GROUPS:
                rows.append((tag, group, *stats(pool, group)))
        yield from table(("Build", "Control", "N", "Control ms", "AH ms", "Sum ×",
                          "GM ×", "Min ×", "Max ×", "W/T/L"), rows)

    yield "### When the previews actually moved"
    yield ""
    yield ("A job is active if at least one update changes a displayed answer. "
           "A move to or from no fit counts. These subsets use the Fastest control. "
           "The main comparisons include unchanged displays.")
    yield ""
    yield from table(("Build", "Kind", "Active", "N", "Control ms", "AH ms", "Sum ×", "GM ×",
                      "Min ×", "Max ×", "W/T/L"),
                     ((tag, kind, "yes" if active else "no",
                       *stats(observations(jobs, tag, kind, active), "Fastest"))
                      for kind in t.KINDS for tag in BUILDS for active in (True, False)))

    yield "### Closest competitors and worst ratios"
    yield ""
    yield ("Fastest counts use Direct, Strong, Optimized, Chart, Special order, including "
           "tie resolution. The last two columns identify the job and fastest control at "
           "the lowest ratio on that row.")
    yield ""
    rows = []
    for tag in BUILDS:
        for kind in t.KINDS:
            pool = observations(jobs, tag, kind)
            if pool:
                winners = Counter(compare(cost)[1] for _, cost, _ in pool)
                key, cost, _ = min(pool, key=lambda x: compare(x[1])[0])
                rows.append((tag, kind, *(winners[m] for m in t.CONTROLS), key, compare(cost)[1]))
    yield from table(("Build", "Kind", *t.CONTROLS, "Worst job", "Control"), rows)


def audit(jobs):
    yield "## What changed between frames?"
    yield ""
    yield ("Count each paired job once. Potential is rows times effective edits. Overlap "
           "restricts those pairs to rows containing the edited cell with enough space "
           "for the requested width. Cross requires a threshold crossing. Search counts "
           "crossings that could beat or destroy the current winner. Change counts actual "
           "answer changes. These are structural counts from the oracle. They exclude setup, "
           "registration, checks on historical interests and output assembly.")
    yield ""
    rows = []
    for kind in t.KINDS:
        obs = [work for _, _, work in observations(jobs, "3.13", kind)]
        rows.append((kind, len(obs), sum(w["rows"] for w in obs), sum(w["effective"] for w in obs),
                     sum(w["rows"]*w["effective"] for w in obs),
                     *(sum(w[field] for w in obs) for field in
                       ("overlaps", "crossings", "searches", "changes"))))
    yield from table(("Traffic", "Jobs", "Rows", "Writes", "Potential", "Overlap", "Cross",
                      "Search", "Change"), rows)


def register(scores, order, labels):
    rank = {code: i for i, code in enumerate(order, 1)}
    for code in (*order, *(c for c in t.CODES if c not in scores)):
        meta = (rank.get(code, "—"), f"[{code}]({code}/)", labels.get(code, "—"))
        if code not in scores:
            yield (*meta, "incomplete", *(["—"] * 5))
            continue
        s = scores[code]
        if s.major:
            verdict = "**Major**" + (" strict" if s.strict else "")
        else:
            verdict = "strict" if s.strict else ("robust" if s.robust else "miss")
        yield (*meta, verdict, f"{float(s.ordinary)**0.5:.5f}", f"{float(s.minimum):.5f}",
               f"{float(s.adverse):.5f}", s.active, "/".join(v or "·" for v in s.flags))


def render(frozen, records, hosts, paths):
    seeds = frozen["record"]["seeds"]
    jobs, labels, issues = paired(records, seeds)
    scores = classify(jobs, seeds)
    order = ranking(scores)
    major = [c for c in order if scores[c].major]
    robust = [c for c in order if scores[c].robust]
    strict = [c for c in order if scores[c].strict]
    active = [c for c in order if scores[c].active == 2]
    yield "# Dynamic placement under one-cell edits"
    yield ""
    yield (f"**{len(major)} of 99** applications clear every major gate. "
           f"**{len(robust)}** clear the robustness test and **{len(strict)}** are strict wins. "
           f"These counts overlap. **{len(scores)} of 99** have complete eight-job evidence.")
    yield ""
    yield (f"Among {len(active)} complete applications with at least one preview change on "
           f"both ordinary seeds, {sum(scores[c].major for c in active)} clear the major gates "
           f"and {sum(scores[c].robust for c in active)} clear the robustness test.")
    yield ""
    yield "Major applications in rank order · " + (", ".join(major) or "none")
    yield ""
    yield ("AH is the [previous challenger](../challenge/AH/competitor.py). Its comparators are "
           "Direct, Strong and Optimized from the [original](../programs/AH/trial.py), "
           "the [Chart bitmap specialist](../outsiders/AH/workloads.py) and each application's "
           "own Special. Prior takes the fastest median among the first four controls. "
           "Fastest also includes Special. Both choices use hindsight separately on every job.")
    yield ""
    yield ("Ratios divide control by AH. Above 1 favors AH. Every comparison requires all six methods "
           "and matching task evidence on both builds. Each row can include up to 198 jobs. "
           "Times sum matched medians, Sum × divides those sums, GM weights jobs equally and W/T/L "
           "counts wins, ties and losses for AH. All decisions precede rounding.")
    yield ""
    yield from summaries(jobs)
    yield from audit(jobs)
    yield "## All assigned applications"
    yield ""
    yield ("Every decision uses Fastest on both builds. Major requires ordinary GM at least 2× (G), "
           "each ordinary job above 1× (W), each adverse job at least 0.5× (A) and an ordinary "
           "median control time of at least 50 μs (D). Robust requires W and A. Strict requires "
           "wins on every job including adverse. Missed gates are listed for 3.13/3.15. "
           "A dot means clear. Active is the number of ordinary seeds with any changed preview.")
    yield ""
    yield ("Rank uses the lower two-seed ordinary GM across builds, then the worst adverse ratio "
           "and assignment order. Minimum ratios are over all four jobs of that kind.")
    yield ""
    yield from table(("#", "Code", "Application", "Decision", "Lower GM ×", "Ord min ×",
                      "Adv min ×", "Active", "Missed"), register(scores, order, labels))
    yield "## Failures and scope"
    yield ""
    if issues:
        yield from table(("Code", "Build", "Issue"), issues)
    else:
        yield "No missing or failed comparisons."
        yield ""
    yield ("[Protocol](PLAN.md) · [Source freeze](sources.json) · Seeds " + ", ".join(map(str, seeds)))
    yield ""
    yield "Darwin arm64 CPython · " + " · ".join(hosts.get(tag, {}).get("python", tag+" missing")
                                                 for tag in BUILDS)
    yield ""
    yield "Raw records · " + ", ".join(f"[{p}]({p})" for p in paths)
    yield ""
    yield ("A promising earlier chart comparison motivated this test. Those jobs have no weight here. "
           "All applications implement the same first-fit operation. Their seeds, authors and machine "
           "conditions do not constitute independent random samples of software. This study cannot "
           "establish performance on arbitrary online algorithms.")


def report(files):
    need(files, "no records supplied")
    frozen = t.locked()
    paths = sorted(path.resolve().relative_to(t.HERE.resolve()).as_posix() for path in files)
    need(all(re.fullmatch("[A-Za-z0-9_./-]+", p) for p in paths), "simple paths within placement")
    records, hosts = combine(frozen, files)
    need(t.wire(frozen) == t.wire(t.locked()), "changed source during report")
    return ("\n".join(render(frozen, records, hosts, paths)) + "\n").encode("utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("files", type=Path, nargs="*")
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    need(__debug__, "run with assertions")
    files = args.files or [t.HERE / "py313.json", t.HERE / "py315.json"]
    result = report(files)
    if args.check:
        need(result == args.check.read_bytes(), "report differs")
        print("Report matches")
    else:
        sys.stdout.buffer.write(result)


if __name__ == "__main__":
    main()
