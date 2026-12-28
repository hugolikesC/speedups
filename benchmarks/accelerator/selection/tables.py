"""Paired, per-recipe and per-job reports. No imports of benchmarked code."""
import argparse
from fractions import Fraction
from math import exp, fsum, log
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calibration as c
import evidence as e
import experiment as x
import pinned as p
from pinned import need

PROFILES = ("both", *c.PROFILES)


def medians(job):
    """Twice the median of four recorded rounds after the discarded warm-up."""
    return {m: c.twice(ns[order.index(m)] for ns, order in
                       zip(job["ns"][1:], job["order"][1:])) for m in x.ARMS}


def pair(records, pin):
    need(tuple(e.validate(r, pin) for r in records) == e.BUILDS and
         all(len(r["chunks"]) == e.PARTS for r in records), "expected complete 3.13 then 3.15")
    first, second = records
    need(all(first["runtime"][k] == second["runtime"][k] for k in ("machine", "os")),
         "different platform types")
    entries = {tag: e.slots(rec) for tag, rec in zip(e.BUILDS, records)}
    good, omitted, times = [], [], {}
    for code in p.CODES:
        failures = [f"{tag} {rows[code]['stage']} {rows[code]['reason']}"
                    for tag, rows in entries.items() if rows[code]["status"] != "ok"]
        if failures:
            omitted.append((code, " / ".join(failures)))
        elif len({p.wire(e.identity(rows[code])) for rows in entries.values()}) != 1:
            omitted.append((code, "different training or test data or answers"))
        else:
            good.append(code)
            for tag, rows in entries.items():
                for i, job in enumerate(rows[code]["jobs"]):
                    times[tag, code, i] = medians(job)
    return entries, good, omitted, times


def grid(header, rows):
    yield "| " + " | ".join(header) + " |"
    yield "| " + " | ".join(["---"]*len(header)) + " |"
    for row in rows:
        need(len(row) == len(header), "table width")
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def ms(ns):
    return f"{ns/1e6:.5f}"


def factor(a, b):
    return f"{a/b:.4f}"


def outcome(a, b):
    return "win" if a > b else "loss" if a < b else "tie"


def sample(times, tag, codes, profile):
    return [(f"{code}/{seed}/{kind}", times[tag, code, i]) for code in codes
            for i, (seed, kind) in enumerate(x.SAMPLES) if profile in ("both", kind)]


def summary(pairs, method):
    ratios = sorted((Fraction(t["Reference"], t[method]), key) for key, t in pairs)
    wins = sum(r > 1 for r, _ in ratios)
    ties = sum(r == 1 for r, _ in ratios)
    n = len(pairs)
    gm = exp(fsum(log(r) for r, _ in ratios)/n)
    a, b = (sum(t[m] for _, t in pairs) for m in ("Reference", method))
    return (n, ms(a/2), ms(b/2), factor(a, b), f"{gm:.4f}", f"{float(ratios[0][0]):.4f}",
            f"{float(ratios[-1][0]):.4f}", f"{wins}/{ties}/{n-wins-ties}", ratios[0][1])


def totals(times, tag, codes, policy):
    return tuple(sum(times[tag, code, i][name] for code in codes for i in range(len(x.SAMPLES)))
                 for name in ("Reference", policy))


def when(a, b, cost):
    n = c.break_even(a, b, cost)
    return "never" if n is None else n


def overhead(entries, times, good):
    yield "## Paying for calibration"
    yield ""
    yield ("One cycle repeats one job from each test seed and load for each recipe. "
           "The model charges one calibration per recipe, then repeats measured job medians. "
           "A cycle uses four jobs per recipe. Ratios at 1, 10 and 100 cycles include all "
           "calibration costs. BE is the first whole cycle at or below reference cost. "
           "Ready BE assumes example jobs already exist. Never counts recipes without positive "
           "steady savings in this mix. Small differences can make the estimates unstable.")
    yield ""
    aggregate, rows = [], []
    for tag in e.BUILDS:
        for policy in c.POLICIES:
            receipts = [entries[tag][code]["fits"][policy] for code in good]
            sums = {k: sum(r[k] for r in receipts)
                    for k in ("samples_ns", "fit_ns", "release_ns", "elapsed_ns")}
            cost = sum(map(c.expense, receipts))
            a, b = totals(times, tag, good, policy)
            aggregate.append((tag, policy, ms(sums["samples_ns"]), ms(sums["fit_ns"]),
                              ms(sums["elapsed_ns"]), ms(sums["release_ns"]), ms(cost),
                              *(factor(n*a, n*b+2*cost) for n in (1, 10, 100)),
                              when(a, b, cost), when(a, b, sums["fit_ns"]),
                              sum(when(*totals(times, tag, [code], policy), c.expense(r)) == "never"
                                  for code, r in zip(good, receipts))))
            for code, receipt in zip(good, receipts):
                costs = c.expense(receipt)
                left, right = totals(times, tag, [code], policy)
                names = ", ".join(("all" if key is None else str(int(key)))+"="+name[0].upper()
                                  for key, name in receipt["decisions"])
                rates = []
                for profile in c.PROFILES:
                    subset = sample(times, tag, [code], profile)
                    rates.append(factor(sum(v["Reference"] for _, v in subset),
                                        sum(v[policy] for _, v in subset)))
                rows.append((code, tag, policy, names, ms(costs), ms(receipt["fit_ns"]),
                             *rates, factor(left, right), factor(left, right+2*costs),
                             when(left, right, costs), when(left, right, receipt["fit_ns"])))
    yield ("Times are milliseconds. Internal time is already part of Fit. "
           "Total adds sample preparation, Fit and sample release.")
    yield ""
    yield from grid(("Build", "Policy", "Prepare", "Fit", "Internal", "Drop", "Total",
                     "1 ×", "10 ×", "100 ×", "BE", "Ready BE", "Never"), aggregate)
    yield "### Each recipe"
    yield ""
    yield ("R means reference, I means integrated. The label all covers all inputs. "
           "0 and 1 are the observed feature values. An unseen value defaults to R. "
           "Local, turnover and steady ratios exclude calibration. First includes it.")
    yield ""
    yield from grid(("Slot", "Build", "Policy", "Learned", "Total ms", "Fit ms", "Local ×",
                     "Turnover ×", "Steady ×", "First ×", "BE", "Ready BE"), rows)


def decisions(entries, times, good):
    yield "## Choices and held outcomes"
    yield ""
    yield ("The faster fixed path is selected in hindsight from Reference and Integrated. "
           "A miss is a slower recorded path choice, ignoring dispatch. A loss in the job table "
           "uses the actual elapsed median including dispatch. Feature work stays in that clock.")
    yield ""
    rows = []
    for tag in e.BUILDS:
        for policy in c.POLICIES:
            for profile in PROFILES:
                pairs = [(entries[tag][code]["jobs"][i], times[tag, code, i]) for code in good
                         for i, (_, kind) in enumerate(x.SAMPLES) if profile in ("both", kind)]
                chosen = [job["choices"][policy].title() for job, _ in pairs]
                misses = sum(cost[arm] > min(cost["Reference"], cost["Integrated"])
                             for arm, (_, cost) in zip(chosen, pairs))
                best = sum(min(v["Reference"], v["Integrated"]) for _, v in pairs)
                actual = sum(v[policy] for _, v in pairs)
                rows.append((tag, policy, profile, len(pairs), chosen.count("Integrated"),
                             chosen.count("Reference"), misses, factor(best, actual)))
    yield from grid(("Build", "Policy", "Load", "N", "I", "R", "Miss", "Faster / policy"), rows)

    yield "### Every held job"
    yield ""
    yield ("Times are milliseconds. G is the computed feature. Choice columns report the method "
           "selected by each trained policy. Ratios and outcomes compare to Reference.")
    yield ""
    rows = []
    for code in good:
        for i, (seed, load) in enumerate(x.SAMPLES):
            for tag in e.BUILDS:
                saved = entries[tag][code]
                job = saved["jobs"][i]
                cost = times[tag, code, i]
                rows.append((f"[{code}](../recipes/{code}/example.py)", saved["label"], tag, seed, load,
                             int(job["info"]["shape"]), *(ms(cost[m]/2) for m in x.ARMS),
                             *(job["choices"][m][0].upper() for m in c.POLICIES),
                             *(factor(cost["Reference"], cost[m])+" "+outcome(cost["Reference"], cost[m])
                               for m in x.ARMS[1:])))
    yield from grid(("Slot", "Recipe", "Build", "Seed", "Load", "G", *x.ARMS,
                     "Tuned chose", "Shape chose", "I ×", "Tuned ×", "Shape ×"), rows)


def report(records, pin):
    entries, good, omitted, times = pair(records, pin)
    env = records[0]["runtime"]
    versions = " and ".join(rec["runtime"]["python"] for rec in records)
    yield "# Whole-job selection on published examples"
    yield ""
    yield (f"**{len(good)} of 99** recipes have matched inputs and answers on CPython "
           f"{versions} on {env['os']} {env['machine']}. Tuned learns one choice per recipe. "
           "Shape trains independently using only first and last frames. Both receive "
           "the complete job. Choice is local to each runtime.")
    yield ""
    yield ("The primary comparison is Tuned against Reference, including calibration over "
           "the first four-job cycle. The same designs supply both training and test data. "
           "These held seeds test repetition within published examples. They offer limited "
           "evidence about unrelated applications or future traffic.")
    yield ""
    if omitted:
        yield "## Unpaired recipes"
        yield ""
        yield from grid(("Slot", "Reason"), omitted)
    if good:
        yield from overhead(entries, times, good)
        yield "## Held calls after training"
        yield ""
        yield ("Ratios divide reference time by method time. Above one favors the method. "
               "GM weights jobs equally, Sum divides totals. W/T/L counts strict wins, ties "
               "and losses before rounding. Repeated counts recipes winning every job of "
               "that load on both builds. Repeated counts are the same for both build rows.")
        yield ""
        rows = []
        for profile in PROFILES:
            for method in x.ARMS[1:]:
                repeated = sum(all(v["Reference"] > v[method] for tag in e.BUILDS
                                   for _, v in sample(times, tag, [code], profile)) for code in good)
                for tag in e.BUILDS:
                    rows.append((tag, profile, method, *summary(sample(times, tag, good, profile), method),
                                 repeated))
        yield from grid(("Build", "Load", "Method", "N", "Ref ms", "Method ms", "Sum ×",
                         "GM ×", "Min ×", "Max ×", "W/T/L", "Lowest", "Repeated"), rows)
        yield from decisions(entries, times, good)
    yield "[Plan](PLAN.md) · [Pinned sources](sources.json) · [Reproduction](README.md)"
    yield ""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", type=Path, nargs="*", default=[p.HERE/"py313.json", p.HERE/"py315.json"])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    text = "\n".join(report([p.read(path) for path in args.paths], e.locked()))
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
    else:
        sys.stdout.write(text)
