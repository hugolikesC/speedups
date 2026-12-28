"""Compact paired summary from verified locality records, with failed slots retained."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from locality import ARMS, HERE, POLICIES, c, e, key, locked, need, p, verify
from tables import factor, grid, ms, summary, when


def pair(records, pin):
    need(tuple(verify(r, pin) for r in records) == e.BUILDS, "expected 3.13 and 3.15")
    need(all(records[0]["runtime"][k] == records[1]["runtime"][k] for k in ("os", "machine")),
         "different platforms")
    good, omitted = [], []
    for code in p.CODES:
        rows = [r["rows"][code] for r in records]
        faults = [tag + " " + " ".join(row["failure"]) for tag, row in zip(e.BUILDS, rows)
                  if row["failure"]]
        if faults:
            omitted.append((code, " / ".join(faults)))
        elif len({p.wire([r["train"], [j["info"] for j in r["jobs"]]]) for r in rows}) != 1:
            omitted.append((code, "different inputs, replies or grouping keys"))
        else:
            good.append(code)
    return good, omitted


def times(row):
    # Doubled nanoseconds, including doubled costs for exact first-cycle comparisons.
    jobs = [{m: c.twice(ns[order.index(m)] for ns, order in zip(j["ns"][1:], j["order"][1:]))
             for m in ARMS} for j in row["jobs"]]
    steady = {m: sum(job[m] for job in jobs) for m in ARMS}
    first = dict(steady)
    for m in POLICIES:
        first[m] += 2*c.expense(row["fits"][m])
    return {"first": first, "steady": steady, **dict(zip(c.PROFILES, jobs))}


def same_partition(row):
    # Exchanging the two Boolean labels preserves all grouping information.
    infos = row["train"] + [j["info"] for j in row["jobs"]]
    return len({i["shape"] == i["custom"] for i in infos}) == 1


def report(records, pin):
    good, omitted = pair(records, pin)
    versions = " and ".join(r["runtime"]["python"] for r in records)
    platform = records[0]["runtime"]
    yield "# Does a recipe-specific grouping pay for itself?"
    yield ""
    yield (f"Paired **{len(good)} of {len(p.CODES)}** published examples on CPython {versions}, "
           f"{platform['os']} {platform['machine']}. One cycle runs a local and a turnover job "
           "per recipe. Custom uses the supplied Boolean feature. Shape uses a common first/last "
           "frame comparison. Tuned makes one choice per recipe. Each learns from two training jobs.")
    yield ""
    if omitted:
        yield from grid(("Unpaired", "Reason"), omitted)
    if not good:
        return
    comparisons, costs, routes, strata = [], [], [], []
    for version, data in zip(e.BUILDS, records):
        rows = {k: data["rows"][k] for k in good}
        t = {k: times(row) for k, row in rows.items()}
        for same in (True, False):
            slots = [k for k in good if same_partition(rows[k]) == same]
            changed = sum(j["choices"]["Shape"] != j["choices"]["Custom"]
                          for k in slots for j in rows[k]["jobs"])
            ratios = [factor(*(sum(t[k][part][m] for k in slots) for m in ("Shape", "Custom")))
                      if slots else "—" for part in ("first", "steady")]
            strata.append((version, "same" if same else "different", len(slots),
                           2*len(slots), changed, *ratios))
        for part in ("first", "steady", *c.PROFILES):
            for base in ("Shape", "Tuned", "Reference"):
                pairs = [(k, {"Reference": v[part][base], "Custom": v[part]["Custom"]})
                         for k, v in t.items()]
                comparisons.append((version, part, base, *summary(pairs, "Custom")))
        for m in POLICIES:
            fits = [r["fits"][m] for r in rows.values()]
            total = sum(map(c.expense, fits))
            a, b = [sum(v["steady"][name] for v in t.values()) for name in ("Reference", m)]
            never = sum(v["steady"][m] >= v["steady"]["Reference"] for v in t.values())
            costs.append((version, m, ms(sum(f["fit_ns"] for f in fits)), ms(total),
                          factor(a, b+2*total), factor(10*a, 10*b+2*total), factor(a, b),
                          when(a, b, total), never))
            jobs = [j for r in rows.values() for j in r["jobs"]]
            unseen = sum(key(m, j["info"]) not in {key(m, i) for i in r["train"]}
                         for r in rows.values() for j in r["jobs"])
            routes.append((version, m, sum(len(f["decisions"]) == 2 for f in fits), len(jobs),
                           unseen, sum(j["choices"][m] == "integrated" for j in jobs),
                           sum(j["choices"][m] != j["choices"]["Shape"] for j in jobs)))
    yield ("Primary comparison is first cycle against Shape, including all tuning. Steady excludes "
           "tuning. Local and turnover isolate the two held calls. Times are sums of medians in ms. "
           "Ratios divide comparison time by Custom time, so above one favors Custom. GM, extremes "
           "and wins/ties/losses use one paired value per recipe before rounding.")
    yield ""
    yield from grid(("Build", "Scope", "Compare", "N", "Base ms", "Custom ms", "Sum ×",
                     "GM ×", "Min ×", "Max ×", "W/T/L", "Worst slot"), comparisons)
    yield "## Calibration and projected payback"
    yield ""
    yield ("Total setup includes Fit plus generating and dropping the examples. Ratios use Reference "
           "over the listed policy for one cycle, ten cycles or repeated calls after tuning. "
           "BE is the first whole cycle repaying all setup in the pooled mix. Never counts recipes "
           "with no steady savings. Projections assume fixed costs and an unchanged traffic mix.")
    yield ""
    yield from grid(("Build", "Policy", "Fit ms", "Setup ms", "1 ×", "10 ×", "Steady ×", "BE",
                     "Never"), costs)
    yield ("Split counts recipes with two observed training groups. Unseen counts held jobs with "
           "an unfamiliar key, which use Reference. The last column counts route disagreements.")
    yield ""
    yield from grid(("Build", "Policy", "Split", "Held", "Unseen", "Integrated", "Diff vs Shape"), routes)
    yield ("Two features give the same partition if their labels agree on all four jobs or "
           "always invert. Even then, separate calibrations can choose different routes. "
           "Changed counts held routes that differ. Ratios divide total Shape by Custom time.")
    yield ""
    yield from grid(("Build", "Partition", "Recipes", "Held", "Changed", "First ×", "Steady ×"), strata)
    yield ("Each recipe has one fresh test seed. The functions were written for known recipes. "
           "No inference about unrelated applications follows from this comparison.")
    yield ""
    yield "[Plan](PLAN.md) · [Manifest](sources.json) · [Commands](README.md)"


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("paths", type=Path, nargs="*", default=[HERE/"py313.json", HERE/"py315.json"])
    print("\n".join(report([p.read(f) for f in cli.parse_args().paths], locked())))
