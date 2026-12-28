"""First-report totals and component medians, including all losses."""
import argparse
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d
from driver import need, runner


def grid(labels, rows):
    head = labels.split("|")
    for row in [head, ["---"]*len(head), *rows]:
        need(len(row) == len(head), "wrong table width")
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def medians(job):
    """Twice the six-run median for each interval, in nanoseconds."""
    trials = job["trials"]
    stats = {}
    for key in d.ARMS:
        for field in (*d.PARTS[key], "total"):
            stats[key, field] = d.old.twice(t[key][field] for t in trials)
        stats[key] = stats[key, "total"]
    stats["T", "setup"] = d.old.twice(t["T"]["total"] - t["T"]["run"] for t in trials)
    return stats


def ms(value):
    return f"{value/2e6:.5f}"


def div(a, b):
    return f"{a/b:.4f}"


def saved(control, target):
    return f"{100*(control-target)/control:.2f}%"


def counts(pairs):
    results = [(x > y) - (x < y) for x, y in pairs]
    return "/".join(str(results.count(v)) for v in (1, 0, -1))


def summary(label, costs):
    h, f, t = (sum(row[arm] for row in costs) for arm in d.ARMS)
    fb = sum(row["F", "bind"] for row in costs)
    ts = sum(row["T", "setup"] for row in costs)
    return [label, len(costs), ms(h), ms(f), ms(t), div(h, f), saved(h, f),
            counts((r["H"], r["F"]) for r in costs),
            div(t, f), counts((r["T"], r["F"]) for r in costs),
            ms(fb), ms(ts), saved(ts, fb)]


def section(record, backend):
    native = backend == "native"
    title = "Native integer subset" if native else "Portable Python"
    build = record["runtime"]["python"]
    section = record[backend]
    yield f"## {title} on {build}"
    yield ""
    if native:
        charge = 2*(section["build"] + section["load"])
        yield (f"One build took {ms(2*section['build'])} ms. One load took "
               f"{ms(2*section['load'])} ms. The native library was {section['size']} bytes. "
               "The main table assumes the extension is already available.")
        yield ""
    totals, jobs, parts, cold, panel = [], [], [], [], []
    for task in runner.tasks(native):
        rows = []
        held = section["rows"][task.name]["held"]
        for (seed, load), job in zip(d.HELD, held):
            key = [task.name, seed, load]
            stats = medians(job)
            rows.append(stats)
            panel.append((load, stats))
            h, f, t = (stats[arm] for arm in d.ARMS)
            choices = Counter(tr["T"]["choice"] for tr in job["trials"])
            routes = ", ".join(f"{k} ×{v}" for k, v in sorted(choices.items()))
            wins = counts((r["H"]["total"], r["F"]["total"]) for r in job["trials"])
            faster = " ".join(arm for arm in "HT" if stats[arm] < f) or "—"
            jobs.append([*key, job["first"], routes, ms(h), ms(f), ms(t), div(h, f), div(t, f),
                         wins, faster])
            parts.append([*key, *(ms(stats[a, b]) for a, b in
                                   (("F", "bind"), ("F", "run"), ("T", "bind"), ("T", "generate"),
                                    ("T", "tune"), ("T", "setup"), ("T", "run")))])
            if native:
                cold.append([*key, ms(h), ms(f+charge), ms(t+charge),
                             f"{h/(f+charge):.6f}", div(t+charge, f+charge)])
        totals.append(summary(task.name, rows))
    totals += [summary(load, [stats for tag, stats in panel if tag == load]) for load in d.x.LOADS]
    totals.append(summary("All", [stats for _, stats in panel]))
    yield "### Application and traffic totals"
    yield ""
    yield ("Times in ms sum individual job medians. The traffic rows split the same jobs. "
           "Both W/T/L columns count F wins, ties and losses versus the named method. "
           "A negative time saving means F took longer. The final three columns compare "
           "setup alone. F setup covers binding. T setup covers binding, generating samples "
           "and tuning. F still chooses a route inside the charged run.")
    yield ""
    yield from grid("Group|Jobs|H|F|T|H/F|Saved vs H|W/T/L vs H|T/F|W/T/L vs T|"
                    "F setup|T setup|Setup saved vs T", totals)
    yield "### Every first job"
    yield ""
    yield ("The route for F comes from a separate check with a counted baseline. "
           "Reference means F dispatched to the existing function after binding. "
           "T choices count all six fresh selections. Times are in ms. W/T/L compares F "
           "against H within individual permutations. The last column lists methods with "
           "a strictly lower median than F before rounding.")
    yield ""
    yield from grid("Application|Seed|Traffic|F route|T choices|H|F|T|H/F|T/F|W/T/L vs H|Faster than F", jobs)
    yield "### Components of each first job"
    yield ""
    yield ("Times in ms. T setup measures the interval from before binding to the end of tuning. "
           "It includes the previous three T columns. Each column has its own median, so adding "
           "the displayed medians can give a different result from the total.")
    yield ""
    yield from grid("Application|Seed|Traffic|F bind|F run|T bind|T generate|T tune|T setup|T run", parts)
    if native:
        yield "### Paying to build and load for a single job"
        yield ""
        yield ("Add the measured one-time charge to the median for F and separately to T. "
               "H has no native setup. Times in ms. This is a projection for one use of a new "
               "build, including cases that ultimately selected the reference.")
        yield ""
        yield from grid("Application|Seed|Traffic|H|F plus build and load|T plus build and load|H/F|T/F", cold)


def report(records, pin):
    need([runner.validate(r, pin) for r in records] == ["3.13", "3.15"], "expected 3.13 then 3.15")
    a, b = records
    need(all(a["runtime"][key] == b["runtime"][key] for key in ("machine", "os")) and
         (a["native"] is None) == (b["native"] is None), "incompatible recordings")
    yield "# Can the first complete job beat the original function?"
    yield ""
    yield ("H calls the handwritten function. F builds the stream and uses `first` once. "
           "T builds an independent stream, generates examples, tunes and runs one held job. "
           "**H/F above one means F beat direct Python.** T/F compares F with tuning. "
           "The benefit of avoiding training does not establish a saving against H.")
    yield ""
    yield ("Each job contains eight frames. Each median uses six independent program constructions "
           "or direct calls on identical inputs, one for every order. The process, imported "
           "modules and engine configuration are shared. Local and churn are generator labels. "
           "The native section repeats only the eligible tasks. Small differences may reflect noise.")
    yield ""
    yield "[Registered plan](PLAN.md) · [Source lock](sources.json) · [Reproduction](README.md)"
    yield ""
    for backend in ("portable", "native"):
        for record in records:
            if record[backend] is not None:
                yield from section(record, backend)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("files", nargs="*", type=Path)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    files = args.files or [d.HERE/"py313.json", d.HERE/"py315.json"]
    need(len(files) == 2, "supply two records")
    output = "\n".join(report([runner.read(f) for f in files], runner.locked())).encode("utf8")
    if args.out:
        with args.out.open("xb") as stream:
            stream.write(output)
    else:
        sys.stdout.buffer.write(output)


if __name__ == "__main__":
    main()
