"""Verify the batches, join both builds and report all 99 redesigns."""
import argparse
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from math import prod
from pathlib import Path
import re
from statistics import geometric_mean
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as t
from trial import e, need

BUILDS = ("3.13", "3.15")


def references(stage):
    return tuple(m for m in e.METHODS[stage] if m != "improved")


def combine(frozen, files):
    records, hosts, partitions = {}, {}, {}
    for path in files:
        body = t.verify(t.read(path), frozen)
        tag = t.build(body["runtime"])
        split = body["batch"].split("/")[1]
        need(hosts.setdefault(tag, body["runtime"]) == body["runtime"], "mixed builds")
        need(partitions.setdefault(tag, split) == split, "mixed partitions")
        for code in body["sequence"]:
            need((code, tag) not in records, "duplicate recording " + code)
            records[code, tag] = body["programs"][code]
    return records, hosts


def matched(job, names):
    """All named controls required. Never use a surviving subset as a fallback."""
    if "error" in job or any(m in job["errors"] for m in (*names, "direct", "improved")):
        return None
    best = min(names, key=lambda m: e.twice(job, m))
    reference, improved = e.twice(job, best), e.twice(job, "improved")
    return Fraction(reference, improved), reference, improved, best


@dataclass(frozen=True)
class Score:
    count: int
    lower: Fraction
    weakest: tuple
    adverse: Fraction
    flags: tuple

    @property
    def major(self):
        return not any(self.flags)

    @property
    def robust(self):
        return all("W" not in value and "A" not in value for value in self.flags)

    @property
    def strict(self):
        return self.robust and self.adverse > 1


def score(code, stage, seeds, builds):
    products, families, flags, minima = [], [], [], []
    for tag in BUILDS:
        jobs = builds[tag]["jobs"]
        ordinary, adverse, medians = [], [], []
        for kind in e.KINDS[stage]:
            pair = []
            for seed in seeds:
                job = jobs[f"{code}/{stage}/{kind}/{seed}"]
                value = matched(job, references(stage))
                need(value is not None, "partial method in score")
                ratio, baseline, _, _ = value
                if kind == "adverse":
                    adverse.append(ratio)
                else:
                    pair.append(ratio)
                    medians.append(baseline)
            if pair:
                ordinary.extend(pair)
                families.append((prod(pair), stage, tag, kind))
        middle = len(medians) // 2
        products.append(prod(ordinary))
        minima.append(min(adverse))
        tests = dict(G=products[-1] >= 2**len(ordinary), W=min(ordinary) > 1,
                     A=minima[-1] >= Fraction(1, 2),
                     D=sum(sorted(medians)[middle-1:middle+1]) >= 200_000)
        flags.append("".join(letter for letter, passed in tests.items() if not passed))
    return Score(len(ordinary), min(products), min(families, key=lambda x: x[0]),
                 min(minima), tuple(flags))


def classify(records, seeds):
    scores = {s: {} for s in e.STAGES}
    exclusions = []
    for code in t.CODES:
        for stage in e.STAGES:
            complete = {}
            for tag in BUILDS:
                if (code, tag) not in records:
                    exclusions.append((code, stage, tag, "recording missing"))
                    continue
                entry = records[code, tag][stage]
                problems = e.issues(entry)
                notes = ["warning " + w for w in entry.get("warnings", [])]
                if problems or notes:
                    exclusions.append((code, stage, tag, ", ".join(problems + notes)))
                if not problems:
                    complete[tag] = entry
            if len(complete) == 2:
                left, right = (t.strip({stage: v})[0] for v in complete.values())
                if t.wire(left) != t.wire(right):
                    exclusions.append((code, stage, "both", "different labels, inputs or outputs"))
                else:
                    scores[stage][code] = score(code, stage, seeds[stage], complete)
    return scores, exclusions


def ranks(scores):
    paired = {}
    for code in t.CODES:
        if all(code in stage for stage in scores.values()):
            pair = [s[code] for s in scores.values()]
            paired[code] = (min(s.weakest[0] for s in pair), min(s.adverse for s in pair))
    return sorted(paired, key=paired.get, reverse=True)


def table(headers, rows):
    yield "| " + " | ".join(headers) + " |"
    yield "| " + " | ".join(["---"]*len(headers)) + " |"
    for row in rows:
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def jobs(records, stage, tag, adverse):
    for code in t.CODES:
        if (code, tag) not in records:
            continue
        entry = records[code, tag][stage]
        if entry.get("problems"):
            continue
        for key, row in sorted(entry.get("jobs", {}).items()):
            if (key.split("/")[2] == "adverse") == adverse:
                yield key, row


def summaries(records):
    stats, lows = [], []
    for stage in e.STAGES:
        for tag in BUILDS:
            for adverse in (False, True):
                label = (stage, tag, "adverse" if adverse else "ordinary")
                pool = list(jobs(records, stage, tag, adverse))
                controls = references(stage)
                for method in ("Fastest", *controls):
                    names = controls if method == "Fastest" else (method,)
                    found = [(key, row) for key, job in pool if (row := matched(job, names))]
                    if not found:
                        stats.append((*label, method, 0, "—", "—", "—", "—"))
                        continue
                    rates, left, right, fastest = zip(*(p[1] for p in found))
                    wins = sum(x > 1 for x in rates)
                    ties = sum(x == 1 for x in rates)
                    wtl = f"{wins}/{ties}/{len(rates)-wins-ties}"
                    stats.append((*label, method, len(rates), f"{sum(left)/2_000_000:.3f}",
                                  f"{sum(right)/2_000_000:.3f}", f"{geometric_mean(rates):.4f}", wtl))
                    if method == "Fastest":
                        key, low = min(found, key=lambda p: p[1][0])
                        freq = Counter(fastest)
                        counts = "/".join(str(freq[name]) for name in controls)
                        lows.append((*label, counts, f"{float(low[0]):.5f}", key, low[-1]))
    return stats, lows


def stage_cell(s):
    if s is None:
        return "unscored"
    flags = "pass" if s.major else "/".join(flag or "·" for flag in s.flags)
    return f"{float(s.lower)**(1/s.count):.5f} {flags}"


def leaderboard(scores, order):
    rank = {code: i for i, code in enumerate(order, 1)}
    for code in (*order, *(c for c in t.CODES if c not in rank)):
        values = [s.get(code) for s in scores.values()]
        verdict, weak, adverse = "incomplete", "—", "—"
        if code in rank:
            strict = all(s.strict for s in values)
            if all(s.major for s in values):
                verdict = "**Major**" + (" + strict" if strict else "")
            elif strict:
                verdict = "strict"
            else:
                verdict = "robust" if all(s.robust for s in values) else "miss"
            rate, stage, tag, kind = min((s.weakest for s in values), key=lambda x: x[0])
            weak = f"{float(rate)**0.5:.5f} {tag} {kind}"
            adverse = f"{float(min(s.adverse for s in values)):.5f}"
        yield (rank.get(code, "—"), f"[{code}]({code}/)", verdict,
               *map(stage_cell, values), weak, adverse)


def render(frozen, records, hosts, paths):
    seeds = frozen["record"]["seeds"]
    scores, exclusions = classify(records, seeds)
    order = ranks(scores)
    major = [c for c in order if all(s[c].major for s in scores.values())]
    robust = [c for c in order if all(s[c].robust for s in scores.values())]
    strict = [c for c in order if all(s[c].strict for s in scores.values())]
    yield "# Can redesigns beat strong controls on other applications?"
    yield ""
    yield (f"**{len(major)} of 99** meet every major gate. **{len(robust)}** meet the robustness "
           f"rule and **{len(strict)}** win every job. These counts overlap. "
           f"**{len(order)} of 99** have complete evidence on both stages and builds.")
    yield ""
    yield "Major results in consistency order · " + (", ".join(major) or "none")
    yield ""
    yield "Robust results in consistency order · " + (", ".join(robust) or "none")
    yield ""
    yield ("The [fixed plan](PLAN.md) compares Improved with the fastest of Direct, Strong, Optimized "
           "and Rival on each job. Transfer adds the application's own Special. Every control is required "
           "even on adverse inputs. Divide the control's median by Improved on that job. Above 1 favors Improved.")
    yield ""
    yield ("Major requires an ordinary geometric mean of at least 2× (G), a strict win on each ordinary "
           "job (W), each adverse ratio at least 0.5× (A) and a median ordinary control time of at least "
           "50 μs (D), separately on each build and stage. Robust requires W and A. Strict requires a "
           "win on every ordinary and adverse job.")
    yield ""
    yield from table(("Stage", "Paired /99", "Major", "Robust", "Strict"),
                     ((stage, len(items), *(sum(getattr(s, test) for s in items.values())
                                             for test in ("major", "robust", "strict")))
                      for stage, items in scores.items()))
    lead = [c for c, s in scores["original"].items() if s.major]
    lost = sum(c not in scores["transfer"] for c in lead)
    yield (f"Of {len(lead)} Original leads, {lost} lack a complete Transfer comparison and "
           f"{len(lead)-lost-len(major)} miss a Transfer gate.")
    yield ""
    yield "## Consistency and decisions"
    yield ""
    yield ("Rank uses the weakest two-seed ordinary geometric mean across eight family and build "
           "combinations, then the minimum individual adverse ratio and assignment order. "
           "Ordinary names first, second and third belong to Original. The family called ordinary "
           "belongs to Transfer. Each stage shows the lower build GM with missed gates for 3.13/3.15 "
           "(· means clear). Decisions and ties precede display rounding.")
    yield ""
    yield from table(("#", "Code", "Decision", "Original ×", "Transfer ×", "Weakest ×", "Adverse ×"),
                     leaderboard(scores, order))
    stats, lows = summaries(records)
    yield "## Matched jobs and counterexamples"
    yield ""
    yield ("Fastest includes only jobs with every required method. The other rows require Direct, "
           "Improved and the named control. A job may be available for an individual comparison "
           "without completing its target. Times sum the paired medians in milliseconds. GM weights "
           "jobs equally. W/T/L counts wins, ties and losses for Improved.")
    yield ""
    yield from table(("Stage", "Build", "Traffic", "Control", "Jobs", "Control ms", "Improved ms",
                      "GM ×", "W/T/L"), stats)
    yield ("Fastest counts follow Direct, Strong, Optimized, Rival and, on Transfer, Special. "
           "Ties use this order. The worst job is the lowest individual ratio on the Fastest row.")
    yield ""
    yield from table(("Stage", "Build", "Traffic", "Fastest counts", "Min ×", "Job", "Control"), lows)
    yield "## Missing comparisons and diagnostics"
    yield ""
    if exclusions:
        yield ("An @0 suffix means setup or warmup. Later numbers identify scored passes. "
               "Warnings retain the recorded seed weights. A mismatch includes the digest of the wrong literal.")
        yield ""
        yield from table(("Code", "Stage", "Build", "Detail"), exclusions)
    else:
        yield "No missing comparisons, recorded failures or repeated-input flags."
        yield ""
    yield "## Evidence and limits"
    yield ""
    yield ("[Frozen sources](sources.json) · [Original programs](../programs/) · [Rivals](../challenge/) · "
           "[Transfer applications](../outsiders/)")
    yield ""
    yield "Seeds · " + " · ".join(f"{s} {', '.join(map(str, seeds[s]))}" for s in e.STAGES)
    yield ""
    yield "Darwin arm64 builds · " + " · ".join(hosts.get(v, {}).get("python", v + " missing") for v in BUILDS)
    yield ""
    yield "Raw batches · " + ", ".join(f"[{p}]({p})" for p in paths)
    yield ""
    yield ("The original applications were available to the redesign authors. Transfer generators "
           "come from another study and the implementations share contracts and reference code. "
           "Fresh seeds do not make these independent random samples. Small differences can reflect "
           "noise. Replaying evidence checks agreement on supplied inputs and cannot authenticate "
           "elapsed times or prove universal speedups.")


def report(files):
    need(files, "no recording batches")
    frozen = t.locked()
    paths = sorted(p.resolve().relative_to(t.HERE.resolve()).as_posix() for p in files)
    need(all(re.fullmatch("[A-Za-z0-9_./-]+", p) for p in paths), "simple relative paths required")
    records, hosts = combine(frozen, files)
    need(t.wire(frozen) == t.wire(t.locked()), "changed inputs")
    return ("\n".join(render(frozen, records, hosts, paths)) + "\n").encode("utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("files", nargs="*", type=Path)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    need(__debug__, "run with assertions")
    files = args.files or sorted((t.HERE / "records").glob("*.json"))
    result = report(files)
    if args.check:
        need(args.check.read_bytes() == result, "report differs")
        print("Report matches")
    else:
        sys.stdout.buffer.write(result)


if __name__ == "__main__":
    main()
