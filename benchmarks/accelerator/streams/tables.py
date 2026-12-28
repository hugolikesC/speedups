"""Render the verified whole-stream study with every measured comparison."""
import argparse
from fractions import Fraction
from math import exp, fsum, log
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d
from protocol import TEST, twice, need


def medians(job):
    return {arm: twice(times[order.index(arm)] for times, order in
                       zip(job["ns"][1:], job["order"][1:])) for arm in job["order"][0]}


def payback(baseline, learned, overhead):
    gain = baseline-learned
    return "never" if gain <= 0 else (2*overhead+gain-1)//gain


def ms(ns):
    return f"{ns/1e6:.5f}"


def ratio(a, b):
    return f"{a/b:.3f}"


def grid(header, rows):
    yield "| " + " | ".join(header) + " |"
    yield "| " + " | ".join(["---"]*len(header)) + " |"
    for row in rows:
        need(len(header) == len(row), "different row widths")
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def summary(values, method):
    selected = [(job, row) for job, row in values if method in row]
    pairs = [(Fraction(row[method], row["learned"]), job) for job, row in selected]
    n = len(pairs)
    wins = sum(x > 1 for x, _ in pairs)
    ties = sum(x == 1 for x, _ in pairs)
    a, b = (sum(row[m] for _, row in selected) for m in (method, "learned"))
    gm = exp(fsum(log(x) for x, _ in pairs)/n)
    return (n, ms(a/2), ms(b/2), ratio(a, b), f"{gm:.3f}", f"{float(min(pairs)[0]):.3f}",
            f"{float(max(pairs)[0]):.3f}", f"{wins}/{ties}/{n-wins-ties}", min(pairs)[1])


def section(records, pin, backend):
    native = backend == "native"
    yield "## " + ("With native integer programs" if native else "Portable Python")
    yield ""
    if native:
        yield ("Only integer-enabled tasks repeat here. Build and load are outside the "
               "stream costs. These comparisons are paired within the section.")
        yield ""
        yield from grid(("Build", "Compile ms", "Load ms", "Bytes"), [
            (rec["runtime"]["python"], ms(rec[backend]["build"]), ms(rec[backend]["load"]),
             rec[backend]["size"]) for rec in records])
    setups, costs, details, totals = [], [], [], []
    for rec in records:
        tag = rec["runtime"]["python"]
        samples = []
        for task in d.tasks(native):
            item = rec[backend]["rows"][task.name]
            fit = item["receipt"]
            labels = dict(fit["decisions"])
            bind = item["bind"]
            train = item["generate"] + item["tune"]
            charge = bind+train
            timings = list(map(medians, item["held"]))
            amounts = {m: sum(t[m] for t in timings) for m in timings[0]}
            fixed = min(task.methods, key=amounts.__getitem__)
            h, l, f = (amounts[m] for m in ("hand", "learned", fixed))
            setups.append((tag, task.name, *(ms(v) for v in (bind, item["generate"], item["tune"],
                                                            fit["elapsed"], charge)),
                           *(labels.get(k, "fallback") for k in (True, False))))
            costs.append((tag, task.name, fixed, ms(h/2), ms(f/2), ms(l/2), ratio(h, l+2*charge),
                          ratio(f+2*bind, l+2*charge), payback(h, l, charge), payback(f, l, train),
                          payback(h, l, bind+item["tune"])))
            meta = pin["tasks"][task.name]["jobs"][-len(TEST):]
            for (seed, load), times, job, facts in zip(TEST, timings, item["held"], meta):
                title = f"{task.name}/{seed}"
                losses = ", ".join(m for m in ("hand", *task.methods) if times[m] < times["learned"])
                details.append((tag, title, load, int(facts["group"]), job["route"],
                                *(ms(times[m]/2) if m in times else "—" for m in
                                  ("hand", "reference", "configured", "integers", "table", "learned")),
                                ratio(times["hand"], times["learned"]), ratio(times[fixed], times["learned"]),
                                losses or "—"))
                samples.append((title, load, dict(times, fixed=times[fixed])))
        for profile in ("both", "local", "churn"):
            group = [(key+"/"+kind, times) for key, kind, times in samples if profile in ("both", kind)]
            for method in ("hand", "reference", "configured", "integers", "table", "fixed"):
                if any(method in v for _, v in group):
                    totals.append((tag, profile, method, *summary(group, method)))
    yield "### Setup and decisions"
    yield ""
    yield ("All times are milliseconds. Internal calibration is included in Tune. "
           "Total adds Bind, Generate and Tune. An absent group falls back to reference.")
    yield ""
    yield from grid(("Build", "Task", "Bind", "Generate", "Tune", "Internal", "Total",
                     "Group 1", "Group 0"), setups)
    yield "### Paying for the first four jobs"
    yield ""
    yield ("The three time columns exclude setup. First ratios include setup. BE gives the "
           "first whole four-job cycle at or below control cost, assuming identical future "
           "medians. Ready BE assumes calibration samples already exist and compares to Hand. "
           "Never indicates no positive steady saving in this mix.")
    yield ""
    yield from grid(("Build", "Task", "Fixed", "Hand", "Fixed ms", "Learned", "First Hand ×",
                     "First Fixed ×", "BE Hand", "BE Fixed", "Ready BE"), costs)
    yield "### After setup"
    yield ""
    yield ("GM weights held jobs equally. Sum divides totals. Integer and table comparisons "
           "include only explicitly eligible tasks. W/T/L counts unrounded wins, ties and losses.")
    yield ""
    yield from grid(("Build", "Load", "Control", "N", "Control ms", "Learned ms", "Sum ×",
                     "GM ×", "Min ×", "Max ×", "W/T/L", "Lowest"), totals)
    yield "### Every held stream"
    yield ""
    yield ("G is the feature. Route is the selector's choice. The last column lists all "
           "measured competitors that finished faster than Learned on this job.")
    yield ""
    yield from grid(("Build", "Task / seed", "Load", "G", "Route", "Hand", "Reference", "Configured",
                     "Integers", "Table", "Learned", "Hand ×", "Fixed ×", "Faster"), details)


def report(records, pin):
    need([d.validate(record, pin) for record in records] == ["3.13", "3.15"], "expected 3.13 then 3.15")
    first, second = records
    env = first["runtime"]
    need(all(env[k] == second["runtime"][k] for k in ("machine", "os")) and
         (first["native"] is None) == (second["native"] is None), "incompatible records")
    yield "# Selecting an implementation for a complete stream"
    yield ""
    yield (f"CPython on {env['os']} {env['machine']}. Ratios divide control time by Learned "
           "time. Above one favors Learned. The primary comparison is the cost of serving "
           "the first four held streams against handwritten Python, including setup.")
    yield ""
    yield ("Hand is an independent implementation outside the selector. Reference, Configured "
           "and the explicitly enabled integer and table routes are its candidates. Fixed "
           "takes the fastest single candidate over all four held streams in hindsight. "
           "A selected route can still beat the selector that invokes it.")
    yield ""
    yield from section(records, pin, "portable")
    if first["native"] is not None:
        yield from section(records, pin, "native")
    yield ("Synthetic local and churn jobs test the declared tasks. First and last frames "
           "are available together. Small differences can reflect noise. "
           "[Plan](PLAN.md) · [Reproduction](README.md) · [Lock](sources.json)")
    yield ""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", type=Path, nargs="*", default=[d.HERE/"py313.json", d.HERE/"py315.json"])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    text = "\n".join(report([d.read(path) for path in args.paths], d.locked()))
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
    else:
        sys.stdout.write(text)
