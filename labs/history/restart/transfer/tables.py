"""Summarize and validate the three recorded Git windows without a checkout."""
import argparse
from copy import deepcopy
import json
from statistics import median
import subprocess
import sys

from harness import HERE, TIPS, require

NAMES = {"requests": "Requests", "flask": "Flask", "pytest": "pytest"}
TASKS = {"structure": "Outlines", "lines": "Counts"}
PLANS = ("fresh", "resume", "together")


def validate(recording):
    expected = dict(implementation="CPython", python="3.13.18", system="Darwin",
                    machine="arm64", git="git version 2.56.0")
    require(all(recording[k] == v for k, v in expected.items()), "different environment")
    for job in TASKS:
        rounds = recording["jobs"][job]["rounds"]
        require(len(rounds) == 7, "warmup or measured round missing")
        sizes = set()
        for row in rounds:
            for plan, length in zip(PLANS, (16, 16, 1)):
                calls = row["calls"][plan]
                require(len(calls) == length, "number of launches")
                require(all(type(c["output"]) is int and c["output"] > 0 for c in calls),
                        "invalid output size")
            sizes.add(tuple(c["saved_bytes"] for c in row["calls"]["resume"]))
        require(len(sizes) == 1, "inconsistent snapshot sizes")


def read_all():
    subprocess.run([sys.executable, "-B", HERE / "harness.py", "verify"],
                   check=True, stdout=subprocess.DEVNULL)
    results = {}
    for name in TIPS:
        data = json.loads((HERE / "recordings" / (name + ".json")).read_bytes())
        validate(data)
        inventory = json.loads((HERE / name / "inventory.json").read_bytes())
        results[name] = data, inventory
    return results


def fmt(n):
    return f"{n / 1e6:,.3f}"


def table(header, rows):
    print("| " + " | ".join(header) + " |")
    print("|---|" + "---:|" * (len(header) - 1))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def measured(data, job):
    return [r["calls"] for r in data["jobs"][job]["rounds"][1:]]


def total(calls):
    return sum(c["ns"] for c in calls)


def summarize(data, job):
    rounds = measured(data, job)
    times = [[total(r[p]) for p in PLANS] for r in rounds]
    a, b, c = [median(col) for col in zip(*times)]
    return [fmt(a), fmt(b), fmt(c), f"{a/b:.3f}×", f"{b/c:.3f}×", f"{a/c:.3f}×",
            f"{sum(f > r for f, r, _ in times)}/6"]


def test(data):
    for key in ("git", "implementation", "system", "python", "machine", "size", "count"):
        changed = deepcopy(data)
        row = changed["jobs"]["lines"]["rounds"][1]["calls"]["resume"]
        if key == "size":
            row[2]["saved_bytes"] += 1
        elif key == "count":
            row.pop()
        else:
            changed[key] = ""
        try:
            validate(changed)
        except ValueError:
            continue
        raise ValueError("accepted " + key)
    # Scores use six measured totals and must be independent of the warmup.
    changed = deepcopy(data)
    changed["jobs"]["structure"]["rounds"][0]["calls"]["resume"][1]["ns"] *= 1000
    require(summarize(data, "structure") == summarize(changed, "structure"), "warmup affected results")


def report(studies):
    print("# Keeping file results across Python launches in three more projects\n")
    print("Each row covers 16 consecutive first-parent commits. Fresh and resume "
          "launch Python 16 times. Resume saves a new generation after every "
          "commit, including the first. Together sees the entire history up front "
          "and launches once. Each method returns every result in sorted path order. "
          "See the [preselected inputs](PLAN.md) and [reproduction guide](README.md).\n")
    print("Times are medians of six totals in milliseconds on CPython 3.13.18, "
          "Git 2.56.0 and one arm64 Mac. Ratios divide the medians. The last column "
          "counts rounds where resume beat fresh. The warmup is excluded.\n")
    for job in TASKS:
        print("## " + TASKS[job] + "\n")
        table(["Project", "Fresh", "Resume", "Together", "Fresh / resume",
               "Resume / together", "Fresh / together", "Wins"],
              [[NAMES[n], *summarize(data, job)] for n, (data, _) in studies.items()])
    print("## Inputs for one run of either job\n")
    print("Paths count appearances over all 16 revisions. All three methods "
          "share duplicates within a revision. Checks count file "
          "evaluations. Bytes count uncompressed source received from Git. Unchanged "
          "counts transitions with an identical mapping of selected paths to blobs.\n")
    rows = []
    for name, (_, inv) in studies.items():
        fresh, resume, together = [inv["stats"][p] for p in PLANS]
        rows.append([NAMES[name], sum(c["paths"] for c in fresh),
                     *(sum(c["checks"] for c in group) for group in (fresh, resume, together)),
                     *(f'{sum(c["payload_bytes"] for c in group):,}' for group in (fresh, resume)),
                     sum(not any(delta) for delta in inv["changes"][1:])])
    table(["Project", "Paths", "Fresh checks", "Resume checks", "Together checks",
           "Fresh bytes", "Resume bytes", "Unchanged / 15"], rows)
    print("## Startup and storage\n")
    print("First-call times are medians in milliseconds over six rounds. The file "
          "columns give the largest completed generation and the total bytes written "
          "over 16 replacements. Peak memory and physical disk traffic can differ. "
          "Output is the complete byte count for any one method.\n")
    rows = []
    for name, (data, inv) in studies.items():
        for job in TASKS:
            rounds = measured(data, job)
            first = [fmt(median(row[p][0]["ns"] for row in rounds)) for p in PLANS[:2]]
            sizes = [item["saved_bytes"] for item in rounds[0]["resume"]]
            rows.append([NAMES[name], TASKS[job], *first, f"{max(sizes):,}", f"{sum(sizes):,}",
                         f'{data["jobs"][job]["all"][0]:,}'])
    table(["Project", "Job", "First fresh", "First resume", "Maximum file",
           "Bytes written", "Output bytes"], rows)
    print("## How much extra delay would erase the gain?\n")
    print("This sensitivity calculation adds a fixed delay to each of the 15 "
          "handoffs between workers, with no extra delay after the final answer. "
          "The median threshold is (median fresh − median resume) / 15. The "
          "first-tie threshold uses the smallest paired difference. It marks the "
          "point where resume ceases to win every round. A "
          "positive threshold is the extra time per handoff that brings the "
          "comparison to a tie. A negative value means a loss before any delay "
          "is added. No network transport was measured.\n")
    rows = []
    for name, (data, _) in studies.items():
        for job in TASKS:
            batches = measured(data, job)
            a, b = [[total(row[p]) for row in batches] for p in PLANS[:2]]
            edge = (median(a) - median(b)) / 15
            limit = min(x - y for x, y in zip(a, b)) / 15
            # Count one upload and one download per intermediate file.
            payload = 2 * sum(c["saved_bytes"] for c in batches[0]["resume"][:-1])
            rows.append([NAMES[name], TASKS[job], fmt(edge), fmt(limit), f"{payload:,}"])
    table(["Project", "Job", "Median threshold ms", "First-tie threshold ms",
           "Bytes for 15 round trips"], rows)
    print("Let B be the total in the last column for one upload and one download "
          "of each intermediate file. At v bytes per second, compare "
          "`1000 × B / (15 × v)` milliseconds plus any fixed overhead per handoff "
          "with these thresholds. This assumes that worker times otherwise remain "
          "unchanged and transfers cannot overlap computation.\n")
    print("## Commits with and without file changes\n")
    print("An extra breakdown separates the cold fill, later requests with at "
          "least one changed file and requests with no changes. Within each round "
          "we add the times of the calls in a group, then take the median across "
          "rounds. These totals need not add to the headline medians. A single "
          "together call has no per-revision clocks.\n")
    rows = []
    for name, (data, inv) in studies.items():
        for group in ("changed", "unchanged"):
            ids = [i for i, delta in enumerate(inv["changes"])
                   if i and bool(any(delta)) == (group == "changed")]
            pairs = []
            for job in TASKS:
                rounds = measured(data, job)
                a, b = [median(sum(r[p][i]["ns"] for i in ids) for r in rounds)
                        for p in PLANS[:2]]
                pairs.extend([fmt(a), fmt(b), f"{a/b:.3f}×"])
            rows.append([NAMES[name], group, len(ids), *pairs])
    table(["Project", "Later commits", "Calls", "Fresh outlines", "Resume outlines",
           "Ratio", "Fresh counts", "Resume counts", "Ratio"], rows)
    for name, (data, inv) in studies.items():
        print("## " + NAMES[name] + " measured rounds\n")
        calls = [sum(c["git_calls"] for c in inv["stats"][p]) for p in PLANS]
        print(f"[Raw data](recordings/{name}.json) · [Inventory]({name}/inventory.json) · "
              f"[Revisions]({name}/revisions.txt) · [Source digests]({name}/sources.json)\n")
        print(f"Git launches for fresh, resume and together were {calls[0]}, "
              f"{calls[1]} and {calls[2]} respectively. A worker with no missing "
              "content skips blob transfer.\n")
        rows = []
        for job in TASKS:
            for i, row in enumerate(data["jobs"][job]["rounds"][1:], 1):
                rows.append([TASKS[job], i, " → ".join(row["order"]),
                             *(fmt(total(row["calls"][p])) for p in PLANS)])
        table(["Job", "Round", "Order", "Fresh ms", "Resume ms", "Together ms"], rows)

    print("The recorded times cover source analysis only. No third-party "
          "application or test suite ran during this experiment.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    studies = read_all()
    if args.check:
        for data, _ in studies.values():
            test(data)
        print("Verified all three recordings, invalid metadata and warmup exclusion.")
    else:
        report(studies)
