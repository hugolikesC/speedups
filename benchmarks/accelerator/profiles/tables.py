"""Render setup, whole held costs and break-even for each saved profile."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d
from trial import ARMS, need, twice


def medians(job):
    """Twice each median with the warm-up dropped and disposal added before sorting."""
    sample = {m: [] for m in ARMS}
    for order, row in zip(job["order"][1:], job["rows"][1:]):
        for m, value in zip(order, row["ns"]):
            sample[m].append(value + row["release"].get(m, 0))
    return [twice(sample[m]) for m in ARMS]


def payback(reference, reload, setup):
    saving = reference-reload
    return "never" if saving <= 0 else (2*setup + saving-1)//saving


def us(ns):
    return f"{ns/1000:.3f}"


def factor(a, b):
    return f"{a/b:.3f}"


def grid(columns, rows):
    yield "| " + " | ".join(columns) + " |"
    yield "| " + " | ".join(["---"]*len(columns)) + " |"
    for row in rows:
        need(len(row) == len(columns), "report width")
        yield "| " + " | ".join(map(str, row)) + " |"
    yield ""


def report(records, pin):
    need([d.validate(record, pin) for record in records] == ["3.13", "3.15"], "use 3.13 then 3.15")
    host = records[0]["runtime"]
    need(all(records[1]["runtime"][k] == host[k] for k in ("machine", "system")), "platform mismatch")
    yield "# Saving and reusing whole-job choices"
    yield ""
    yield (f"In-process CPython on {host['system']} {host['machine']}. Times are microseconds. "
           "A fresh plan binds to existing functions. No interpreter startup, imports, disk "
           "access or transfer is included. All four methods return the complete held result.")
    yield ""
    setup, mixes, jobs = [], [], []
    for record in records:
        version = record["runtime"]["python"]
        for case in d.CASES:
            row = record["rows"][case.name]
            trained = row["initial"]
            cost = row["fit"]+row["capture"]
            selected = ", ".join(f"{group or 'all'}={name[0].upper()}" for group, name in trained["choices"])
            setup.append((version, case.name, selected, len(row["profile"].encode("ascii")),
                          us(row["prepare"]), us(row["fit"]), us(trained["elapsed"]),
                          us(row["capture"]), *(us(twice(row["probes"][k])/2) for k in ("save", "load"))))
            r, l, b, t = map(sum, zip(*map(medians, row["jobs"])))
            mixes.append((version, case.name, len(row["jobs"]), factor(r, b+2*cost),
                          factor(r, b), factor(t, b), payback(r, b, cost),
                          payback(r, b, cost+row["prepare"]), payback(t, b, cost),
                          payback(r, l, row["fit"])))
            for i, job in enumerate(row["jobs"]):
                r, l, b, t = medians(job)
                group = pin["cases"][case.name]["jobs"][len(case.train)+i]["label"]
                chosen = dict(trained["choices"])[group]
                n = sum(dict(line["retune"]["choices"])[group] == "accelerated"
                        for line in job["rows"][1:])
                jobs.append((version, f"{case.name} {i+1}", case.held[i], chosen[0].upper(), f"{n}/4",
                             *(us(v/2) for v in (r, l, b, t)), factor(r, b), factor(t, b),
                             payback(r, b, cost), "loss" if b > r else "win" if b < r else "tie"))
    yield "## One-off setup and profile size"
    yield ""
    yield ("R selects the reference and A selects the accelerator. Fit includes the package's "
           "internal calibration. First save is the capture charged once. Save and Load show "
           "medians of eight standalone probes. Prepare generates training examples.")
    yield ""
    yield from grid(("Build", "Task", "Choices", "Bytes", "Prepare", "Fit", "Internal",
                     "First save", "Save", "Load"), setup)
    yield "## Repeating the held mix"
    yield ""
    yield ("One cycle runs each listed job once. First divides reference time by fit, first "
           "save and one cycle of Reload. Steady excludes fit and first save. Retune / "
           "Reload compares steady calls. Above one favors Reload.")
    yield ""
    yield ("Break-even columns count whole cycles. BE charges Fit and First save against "
           "Reference. With prep adds example generation once. Vs retune uses repeated "
           "Retune as baseline. Live BE charges only Fit against Reference while keeping "
           "the trained plan. Never means no measured positive savings in this mix.")
    yield ""
    yield from grid(("Build", "Task", "Jobs", "First ×", "Steady ×", "Retune / Reload",
                     "BE", "With prep", "Vs retune", "Live BE"), mixes)
    yield "## Repeating each job alone"
    yield ""
    yield ("Input gives bytes or the watched stream's demand pattern. Live and Reload "
           "use the saved choice. Retune A counts fresh accelerated choices in the four "
           "scored rounds. BE is the number of independent calls including one initial "
           "fit and capture. The last column compares Reload to Reference before rounding.")
    yield ""
    yield from grid(("Build", "Job", "Input", "Choice", "Retune A", *ARMS,
                     "Ref / Reload", "Retune / Reload", "BE", "Reload"), jobs)
    yield ("Break-even is a constant-cost projection. Tiny gaps can be noise, particularly "
           "if both paths call the reference. A saved choice can age poorly if demand, "
           "hardware or implementations change. [Plan](PLAN.md) · [Instructions](README.md)")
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
