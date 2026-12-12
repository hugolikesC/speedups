"""Regenerate the published restart tables from checked measurements, offline."""
import argparse
from copy import deepcopy
from statistics import median

import trial
from work import COMMITS, PLANS, digest, encoded, require

LABEL = {"structure": "Python outlines", "lines": "Byte, line and tab counts"}


def validate(data):
    """Apply the general checks, then check the published run's design."""
    trial.verify(data)
    require((data["implementation"], data["python"], data["system"], data["machine"])
            == ("CPython", "3.13.18", "Darwin", "arm64"), "different recording environment")
    for result in data["jobs"].values():
        sizes = [[item["saved_bytes"] for item in row["calls"]["resume"]]
                 for row in result["rounds"]]
        require(all(row == sizes[0] for row in sizes), "changing generation sizes")


def test_rejections(data):
    def changed(keys, value, seal=True):
        other = deepcopy(data)
        field = other
        for key in keys[:-1]:
            field = field[key]
        field[keys[-1]] = value
        if seal:
            other["sha256"] = digest(encoded({k: v for k, v in other.items() if k != "sha256"}))
        try:
            validate(other)
        except ValueError:
            return
        raise ValueError(f"accepted alteration to {keys}")

    row = ["jobs", "structure", "rounds", 1]
    obs = row + ["calls", "resume", 3]
    changed(["sources", "snapshot.py"], "0" * 64)
    changed(["python"], "3.8")
    changed(["seed"], -1)
    changed(row + ["order"], ["together"] * 3)
    changed(obs + ["ns"], 12345, seal=False)
    changed(obs + ["ns"], True)
    changed(obs + ["stats", "checks"], -1)
    changed(obs + ["stats", "payload_bytes"], 0)
    changed(obs + ["saved_bytes"], 1)
    changed(obs + ["output"], 0)
    changed(obs + ["sha256"], "0" * 64)
    changed(["jobs", "lines", "rounds", 6, "calls", "together"], [])


def sums(row):
    return [sum(o["ns"] for o in row["calls"][p]) for p in PLANS]


def ms(ns):
    return f"{ns / 1e6:,.3f}"


def table(headers, rows):
    print("| " + " | ".join(headers) + " |")
    print("|" + "---|" + "---:|" * (len(headers) - 1))
    for row in rows:
        print("| " + " | ".join(str(x) for x in row) + " |")
    print()


def show(data):
    validate(data)
    inv = trial.read("inventory.json")
    print("# Git scans with a new Python process for every revision\n")
    print(f'{data["implementation"]} {data["python"]} on {data["system"]} '
          f'{data["machine"]}, {data["git"]}. '
          "See the [protocol](PLAN.md), [frozen code](sources.json), "
          "[inputs](revisions.txt) and [raw observations](results.json).\n")
    print("Each total sums the elapsed times of the calls in one round. The table "
          "reports the median of six totals in milliseconds, skipping the initial "
          "warmup. Ratios divide these medians. The first comparison keeps the "
          "number of launches fixed. The last assumes all revisions are available "
          "in advance.\n")
    rows = []
    for job in trial.JOBS:
        times = [sums(r) for r in data["jobs"][job]["rounds"][1:]]
        a, b, c = map(median, zip(*times))
        rows.append((LABEL[job], ms(a), ms(b), ms(c), f"{a/b:.3f}×", f"{b/c:.3f}×",
                     f"{a/c:.3f}×"))
    table(["Job", "Fresh", "Resume", "Together", "Fresh / resume", "Resume / together",
           "Fresh / together"], rows)
    print("## Work for one complete round of either job\n")
    print("An entry is a selected tree record or change record. Input bytes count "
          "uncompressed blob bodies delivered by Git. They exclude metadata, cache "
          "I/O and output. Every method still emits every path.\n")
    rows = []
    for plan in PLANS:
        calls = inv["stats"][plan]
        counts = [sum(c[key] for c in calls) for key in
                  ("git_calls", "entries", "checks", "payload_bytes", "paths")]
        rows.append([plan, len(calls), *(f"{n:,}" for n in counts)])
    table(["Method", "Python launches", "Git launches", "Entries", "Checks",
           "Input bytes", "Paths returned"], rows)
    for job in trial.JOBS:
        result = data["jobs"][job]
        rounds = result["rounds"][1:]
        print("## " + LABEL[job] + "\n")
        sizes = [obs["saved_bytes"] for obs in rounds[0]["calls"]["resume"]]
        print(f'Each plan returned {result["all"][0]:,} bytes. The largest saved generation '
              f'was {max(sizes):,} bytes. The 16 replacements wrote {sum(sizes):,} '
              "bytes of file content in all. The previous file can coexist with its "
              "replacement during a save.\n")
        rows = []
        for i, row in enumerate(rounds, 1):
            rows.append([i, " → ".join(row["order"]), *map(ms, sums(row))])
        table(["Round", "Order", "Fresh ms", "Resume ms", "Together ms"], rows)
        rows = []
        for plan, totals in zip(PLANS, zip(*map(sums, rounds))):
            start = follow = "—"
            if plan != "together":
                calls = [r["calls"][plan] for r in rounds]
                start = ms(median(r[0]["ns"] for r in calls))
                follow = ms(median(sum(x["ns"] for x in r[1:]) for r in calls))
            rows.append((plan, ms(min(totals)), ms(max(totals)), start, follow))
        table(["Method", "Minimum total ms", "Maximum total ms", "First call median ms",
               "Remaining 15 total median ms"], rows)
        print("The following medians describe individual calls. They need not sum to "
              "the median of the totals. A single together call has no per-revision clock.\n")
        rows = []
        for i, rev in enumerate(COMMITS):
            counts = inv["stats"]["resume"][i]
            clocks = [median(row["calls"][p][i]["ns"] for row in rounds)
                      for p in ("fresh", "resume")]
            rows.append([f"`{rev[:9]}`", counts["paths"], counts["checks"],
                         f"{sizes[i]:,}", *map(ms, clocks)])
        table(["Commit", "Paths", "Resume checks", "Saved bytes", "Fresh ms", "Resume ms"],
              rows)
    print("The worker output was checked byte for byte against a full evaluation "
          "during the run. Offline validation checks the stored digests, sources, "
          "counts and schedule. Reproducing the output requires the actual Git objects.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    recording = trial.read("results.json")
    if args.check:
        validate(recording)
        test_rejections(recording)
        print("Verified recording and rejected 12 deliberate changes.")
    else:
        show(recording)
