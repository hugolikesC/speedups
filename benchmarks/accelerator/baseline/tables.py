"""Render costs and every paired outcome from two verified records."""
import argparse
from math import exp, fsum, log
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from driver import ARMS, HELD, ORDERS, TRAIN, need, old, runner


def medians(job):
    return {arm: old.twice(ns[seq.index(arm)] for ns, seq in zip(job["ns"][1:], job["order"][1:]))
            for arm in ARMS}


def interval(control, target, extra):
    """Positive cycle counts where target fits the control budget. Inputs use doubled ns."""
    gain = control - target
    if gain > 0:
        first = max(1, -(-extra // gain))
        return "all" if first == 1 else f"≥{first}"
    if gain == 0:
        return "all" if extra <= 0 else "never"
    last = extra // gain
    return f"1–{last}" if last >= 1 else "never"


def ms(v):
    return f"{v/1e6:.5f}"


def div(a, b):
    return f"{a/b:.3f}"


def faster(h, o, b):
    return " ".join(m for m, v in (("H", h), ("O", o)) if v < b) or "—"


def grid(labels, rows):
    head = labels.split("|")
    for row in [head, ["---"]*len(head), *rows]:
        need(len(row) == len(head), "wrong table width")
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def aggregate(rows, a, b):
    wins = sum(t[a] > t[b] for t in rows)
    ties = sum(t[a] == t[b] for t in rows)
    gm = exp(fsum(log(t[a]/t[b]) for t in rows)/len(rows))
    return (div(sum(t[a] for t in rows), sum(t[b] for t in rows)), f"{gm:.3f}",
            f"{wins}/{ties}/{len(rows)-wins-ties}")


def section(records, pin, backend):
    native = backend == "native"
    yield "## " + ("Native integer program enabled" if native else "Portable Python")
    yield ""
    if native:
        yield "Compilation and loading are separate. Only integer-eligible applications repeat here."
        yield ""
        yield from grid("Python|Compile ms|Load ms|Bytes", [
            [r["runtime"]["python"], ms(r[backend]["build"]), ms(r[backend]["load"]),
             r[backend]["size"]] for r in records])
    cost, setup, details, overview = [], [], [], []
    for rec in records:
        build = rec["runtime"]["python"]
        for pair, order in enumerate(ORDERS):
            prefix = [build, "OB" if order[0] == "original" else "BO"]
            jobs, first = [], []
            for task in runner.tasks(native):
                entry = rec[backend]["rows"][task.name][pair]
                key = [*prefix, task.name]
                overhead = {"hand": 0}
                for arm in order:
                    fit = entry["fits"][arm]
                    values = [fit[k] for k in ("bind", "generate", "tune")]
                    overhead[arm] = 2*sum(values)
                    picks = dict(fit["receipt"]["decisions"])
                    setup.append([*key, arm[0].upper(), *map(ms, values), ms(sum(values)),
                                  picks.get(True, "fallback"), picks.get(False, "fallback")])
                items = list(map(medians, entry["held"]))
                h, o, b = [sum(row[a] for row in items) for a in ARMS]
                co, cb = overhead["original"], overhead["baseline"]
                first.append(dict(zip(ARMS, (h, o+co, b+cb))))
                cost.append([*key, ms(h/2), ms((o+co)/2), ms((b+cb)/2),
                             div(h, b+cb), div(o+co, b+cb), div(h, o+co),
                             interval(h, b, cb), interval(o, b, cb-co), interval(h, o, co),
                             faster(h, o+co, b+cb)])
                for i, ((seed, load), row) in enumerate(zip(HELD, items)):
                    jobs.append((load, row))
                    choices = entry["held"][i]["routes"]
                    group = pin["tasks"][task.name]["jobs"][len(TRAIN)+i]["group"]
                    h, o, b = [row[a] for a in ARMS]
                    details.append([*key, seed, load, int(group), choices["original"],
                                    choices["baseline"], ms(h/2), ms(o/2), ms(b/2),
                                    div(h, b), div(o, b), div(h, o), faster(h, o, b)])
            for profile in ("first", "steady", "local", "churn"):
                rows = first if profile == "first" else [r for kind, r in jobs if profile in ("steady", kind)]
                overview.append([*prefix, profile, len(rows), *aggregate(rows, "hand", "baseline"),
                                 *aggregate(rows, "original", "baseline"), *aggregate(rows, "hand", "original")])
    yield "### Pair totals"
    yield ""
    yield ("First counts four-job application cycles with setup. Steady counts individual jobs "
           "after setup. Local and churn split those same jobs. Each comparison gives "
           "the ratio of sums, geometric mean and unrounded wins/ties/losses for the denominator.")
    yield ""
    yield from grid("Python|Pair|Scope|N|H/B|GM|W/T/L|O/B|GM|W/T/L|H/O|GM|W/T/L", overview)
    yield "### Four jobs including setup"
    yield ""
    yield ("The inequality columns show all projected positive cycle counts at which the "
           "named plan costs at most its comparator. This assumes the same job mix and "
           "medians indefinitely. An initial saving can expire.")
    yield ""
    yield from grid("Python|Pair|Task|H ms|O ms|B ms|H/B|O/B|H/O|B ≤ H|B ≤ O|O ≤ H|Faster than B", cost)
    yield "### Setup and learned routes"
    yield ""
    yield "Group columns give decisions. Reference means direct callbacks in O and the handwritten job in B."
    yield ""
    yield from grid("Python|Pair|Task|Plan|Bind ms|Generate ms|Tune ms|Total ms|Group 1|Group 0", setup)
    yield "### All held jobs after setup"
    yield ""
    yield "G gives the group. The final column lists every method strictly faster than B, before rounding."
    yield ""
    yield from grid("Python|Pair|Task|Seed|Load|G|O route|B route|H ms|O ms|B ms|H/B|O/B|H/O|Faster than B", details)


def report(records, pin):
    need([runner.validate(r, pin) for r in records] == ["3.13", "3.15"], "expect 3.13 then 3.15")
    a, b = records
    need(all(a["runtime"][k] == b["runtime"][k] for k in ("machine", "os")) and
         (a["native"] is None) == (b["native"] is None), "mismatched runs")
    yield "# Giving the learner the handwritten job"
    yield ""
    yield ("H calls the handwritten function directly. O tunes the original routes. B tunes "
           "with H as its reference. Compare H/B for the first four jobs including setup. "
           "Above one favors B. O/B isolates the effect of changing the reference.")
    yield ""
    yield ("Pair OB trains O first. Pair BO repeats the same jobs with B trained first. "
           "Read these as two ordered repeats. The programs and data are shared. "
           "Held execution order is balanced separately within each pair.")
    yield ""
    yield from section(records, pin, "portable")
    if a["native"] is not None:
        yield from section(records, pin, "native")
    yield ("Small differences can reflect noise. [Plan](PLAN.md) · [Reproduction](README.md) "
           "· [Source lock](sources.json)")
    yield ""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path, nargs="*", default=[runner.HERE/f"py{v}.json" for v in (313, 315)])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    text = "\n".join(report([runner.read(f) for f in args.records], runner.locked()))
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as file:
            file.write(text)
    else:
        sys.stdout.write(text)
