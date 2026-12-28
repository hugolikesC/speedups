"""Replay the decision records outside the clock and summarize all assignments."""
import argparse
from collections import Counter
from fractions import Fraction
from math import prod
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as t
from trial import e, need

BUILDS = ("3.13", "3.15")
GROUPS = {name: (name,) for name in ("Direct", "Exact", "Last", "Special")}
GROUPS["Generic"] = ("Direct", "Exact", "Last")
GROUPS["All"] = (*GROUPS["Generic"], "Special")


def table(names, rows):
    yield "| " + " | ".join(names) + " |"
    yield "| " + " | ".join(["---"] * len(names)) + " |"
    for row in rows:
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def gm(values):
    """Integer comparisons round a positive geometric mean to three places."""
    if not values:
        return "—"
    n = len(values)
    raw = prod(values, start=Fraction(1))
    top, bot = raw.numerator * 1000**n, raw.denominator
    lo, hi = 0, 1 << ((top.bit_length() + n - 1) // n)
    while hi - lo > 1:
        middle = (lo + hi) // 2
        if bot * middle**n <= top:
            lo = middle
        else:
            hi = middle
    if bot * (2*lo + 1)**n <= top << n:
        lo += 1
    return f"{lo//1000}.{lo%1000:03d}"


def ms(total2):
    return f"{total2/2_000_000:.3f}"


def diagnostics(panels):
    rows = [(tag, key, flag) for tag, body in panels.items()
            for key, flag in sorted(t.diagnostics(body).items())]
    if rows:
        yield from table(("Run", "Where", "Issue"), rows)
    else:
        yield "No issues recorded."
        yield ""


def selection(dev, choice):
    winner = choice["winner"]
    eligible = t.ranking(dev)
    jobs = t.development_jobs(dev)
    n = sum(j["queries"] for j in jobs)
    yield "## Policy selection on development"
    yield ""
    yield (f"**[{winner}](policies/{winner}/policy.py)** ranked first on CPython {dev['runtime']['python']}. "
           f"{len(eligible)} of 27 policies qualified for selection. The choice minimizes the exact "
           "product of ten doubled medians, with assignment order breaking ties. Each column headed "
           "by a fixture is the geometric mean of Direct divided by that method across its two seeds. "
           f"Calls come from a separate pass over {n:,} requests.")
    yield ""
    rows = []
    for name in (*e.DEV[:3], *eligible, *(c for c in e.POLICIES if c not in eligible)):
        rank = eligible.index(name)+1 if name in eligible else "—"
        link = f"[{name}](policies/{name}/)" if name in e.POLICIES else name
        if any(name in job["errors"] for job in jobs):
            rows.append((rank, link, "excluded", *(["—"] * (3+len(e.development.NAMES)))))
            continue
        readings = [e.twice(j, name) for j in jobs]
        rates = [Fraction(e.twice(j, "Direct"), t2) for j, t2 in zip(jobs, readings)]
        total = sum(j["calls"][name][0] for j in jobs)
        rows.append((rank, link, ms(sum(readings)), gm(rates), sum(r > 1 for r in rates),
                     total, *(gm(rates[i::5]) for i in range(5))))
    yield from table(("#", "Method", "Sum ms", "GM ×", "Wins", "Calls", *e.development.NAMES), rows)
    yield ("[Frozen policies](policies.json) · [Application pins](applications.json) · "
           "[Development record](development.json) · [Decision](choice.json) · [Protocol](PLAN.md)")
    yield ""
    yield f"Transfer seeds are {choice['seeds'][0]} and {choice['seeds'][1]}. The choice is fixed."
    yield ""
    yield from diagnostics({"Development": dev})


def jobs(body, code, kind):
    rows = body["programs"][code].get("jobs", {})
    return [rows.get(f"{code}/{kind}/{s}", {}) for s in body["seeds"]]


def valid(job, names):
    return ("errors" in job and "error" not in job and "Direct" not in job["errors"]
            and all(name not in job["errors"] for name in names))


def pair(job, names):
    if not valid(job, ("Chosen", *names)):
        return None
    best = min(e.twice(job, m) for m in names)
    chosen = e.twice(job, "Chosen")
    return best, chosen, Fraction(best, chosen)


def aggregate(body, kind, names):
    pairs = []
    both = paired = 0
    for code in e.APPS:
        rows = [pair(job, names) for job in jobs(body, code, kind)]
        if all(rows):
            both += all(values[2] > 1 for values in rows)
            paired += 1
        pairs.extend(p for p in rows if p is not None)
    if not pairs:
        return (0,) + ("—",) * 8
    left, right, rates = map(list, zip(*pairs))
    wins = sum(x > 1 for x in rates)
    ties = sum(x == 1 for x in rates)
    return (len(pairs), ms(sum(left)), ms(sum(right)), gm(rates),
            gm([min(rates)]), gm([max(rates)]), f"{wins}/{ties}/{len(rates)-wins-ties}",
            f"{both}/{paired}", gm([Fraction(sum(left), sum(right))]))


def calls(body, kind):
    pool = [job for code in e.APPS for job in jobs(body, code, kind)
            if valid(job, (*GROUPS["Generic"], "Chosen"))]
    counts = {m: sum(j["calls"][m][0] for j in pool) for m in e.TEST[:-1]}
    return (len(pool), sum(j["queries"] for j in pool), sum(j["distinct"] for j in pool),
            *counts.values(), sum(j["calls"]["Chosen"][1] for j in pool))


def paired(panels, code, kind):
    first, second = (body["programs"][code] for body in panels.values())
    if first.get("label") != second.get("label"):
        return False
    a, b = (jobs(body, code, kind) for body in panels.values())
    return all(x.get("input") is not None and x["input"] == y.get("input") and
               x.get("output") == y.get("output") for x, y in zip(a, b))


def weakest(panels, code, kind, group):
    if not paired(panels, code, kind):
        return None
    results = [pair(job, GROUPS[group]) for body in panels.values() for job in jobs(body, code, kind)]
    return min(row[2] for row in results) if all(results) else None


def across(panels):
    rows, summary = [], {g: Counter() for g in ("Generic", "All")}
    for code in e.APPS:
        label = panels["3.13"]["programs"][code].get("label", "—")
        values = []
        for group, totals in summary.items():
            ordinary, adverse = (weakest(panels, code, k, group) for k in e.KINDS)
            values.extend("—" if x is None else gm([x]) for x in (ordinary, adverse))
            if ordinary is not None:
                totals["ordinary"] += 1
                totals["wins"] += ordinary > 1
            if ordinary is not None and adverse is not None:
                totals["complete"] += 1
                totals["guarded"] += ordinary > 1 and adverse >= Fraction(1, 2)
                totals["all"] += ordinary > 1 and adverse > 1
        rows.append((f"[{code}](parameters/{code}/)", label, *values))
    return rows, summary


def transfer(panels, winner):
    rows, checks = across(panels)
    yield "## Application transfer"
    yield ""
    yield (f"The chosen policy **{winner}** is unchanged. Generic compares it with the fastest of "
           "Direct, Exact and Last per job. All also includes the application specialist. "
           "Every named control must succeed. A strict ordinary win here requires both seeds on "
           "both builds. Guarded also requires each adverse ratio to reach 0.5×. "
           "The final column requires strict wins on both kinds of input.")
    yield ""
    yield from table(("Control", "Ordinary /72", "Strict wins", "Complete /72", "Guarded", "Win all"),
                     ((g, v["ordinary"], v["wins"], v["complete"], v["guarded"], v["all"])
                      for g, v in checks.items()))
    yield "### Complete-call medians"
    yield ""
    yield ("Each row has up to 144 jobs. Ratios are control divided by Chosen for the same job. "
           "Above one favors Chosen. W/T/L counts wins, ties and losses. Both counts applications "
           "with two wins among those with two eligible jobs on that build. "
           "GM weights every job equally. Sum × divides the two sums of medians.")
    yield ""
    for kind in e.KINDS:
        yield "#### " + kind.title()
        yield ""
        yield from table(("Build", "Control", "Jobs", "Control ms", "Chosen ms", "GM ×", "Min ×",
                          "Max ×", "W/T/L", "Both", "Sum ×"),
                         ((tag, label, *aggregate(body, kind, names)) for tag, body in panels.items()
                          for label, names in GROUPS.items()))
    yield "### Calls outside the clock"
    yield ""
    yield ("Distinct sums the number of unique settings per job. The last five columns count solver "
           "invocations on the same complete generic comparisons. Proxy counts Chosen calls with "
           "a non-plain-int argument. Special may use a separate algorithm and exposes no common "
           "solver counter. Calls can have very different costs.")
    yield ""
    yield from table(("Build", "Kind", "Jobs", "Settings", "Distinct", "Direct", "Exact", "Last",
                      "Chosen", "Proxy"), ((tag, kind, *calls(body, kind))
                                          for tag, body in panels.items() for kind in e.KINDS))
    yield "### Weakest individual ratios"
    yield ""
    yield ("Each cell shows the minimum of four ratios across two seeds on two builds. "
           "A dash marks incomplete or inconsistent evidence. Values round to three places. "
           "Decisions use exact products and medians.")
    yield ""
    yield from table(("Code", "Application", "Generic ordinary", "Generic adverse",
                      "All ordinary", "All adverse"), rows)
    yield "### Issues and coverage"
    yield ""
    yield from diagnostics(panels)
    diff = [f"{c}/{k}" for c in e.APPS for k in e.KINDS if not paired(panels, c, k)]
    if diff:
        yield "Missing or different labels, inputs or replies across builds include " + ", ".join(diff) + "."
        yield ""
    yield ("These synthetic applications share the integer comparison contract. Reuse changes with "
           "threshold spacing, query order and work per call. Findings on these cases and this machine "
           "do not establish general speed or memory guarantees. Replaying the records checks source "
           "and answer consistency. It cannot authenticate wall-clock observations.")
    yield ""


def report(development_only):
    ctx = t.context("development")
    raw = t.read(t.HERE / "development.json")
    dev = t.verify(raw, ctx)
    lock = t.choose(ctx[0], t.enrollment(ctx[0]), raw)
    need(t.wire(lock) == t.wire(t.read(t.HERE / "choice.json")), "wrong selection")
    choice = lock["record"]
    lines = ["# Learning decisions from comparisons", ""]
    if not development_only:
        panels = {}
        transfer_ctx = t.context("transfer")
        for tag in BUILDS:
            file = "py" + tag.replace(".", "") + ".json"
            item = t.verify(t.read(t.HERE / file), transfer_ctx)
            need(t.runtime(item["runtime"], "transfer") == tag, "record in wrong slot")
            panels[tag] = item
        t.check_again(transfer_ctx)
        lines.extend(transfer(panels, choice["winner"]))
        lines.extend(("Raw transfer records on Darwin arm64 · " + " · ".join(
            f"[CPython {v['runtime']['python']}](py{k.replace('.', '')}.json)"
            for k, v in panels.items()), ""))
    lines.extend(selection(dev, choice))
    t.check_again(ctx)
    return ("\n".join(lines).rstrip() + "\n").encode("utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--development", action="store_true")
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    need(__debug__, "enable assertions")
    output = report(args.development)
    if args.check:
        need(output == args.check.read_bytes(), "report differs")
        print("Report matches")
    else:
        sys.stdout.buffer.write(output)


if __name__ == "__main__":
    main()
