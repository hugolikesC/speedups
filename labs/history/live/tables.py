"""Produce tables for the recorded live-worker experiment without invoking Git."""
import argparse
from copy import deepcopy
from statistics import median

import study
from study import HERE, JOBS, PLANS, PROJECTS, digest, encoded, read_restart, require

LABELS = {"requests": "Requests", "flask": "Flask", "pytest": "pytest", "speedups": "Speedups"}
TITLES = {"structure": "Outlines", "lines": "Byte, line and tab counts"}


def validate(data):
    study.verify(data)
    require((data["system"], data["machine"], data["python"], data["implementation"], data["git"])
            == ("Darwin", "arm64", "3.13.18", "CPython", "git version 2.56.0"),
            "published environment")


def ms(ns):
    return f"{ns / 1e6:,.3f}"


def ratio(a, b):
    return f"{a / b:.3f}×"


def table(headers, rows):
    print("| " + " | ".join(headers) + " |")
    print("|---|" + "---:|" * (len(headers) - 1))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def rounds(data, name, job):
    return data["runs"][name]["jobs"][job]["rounds"][1:]


def totals(rows, plan):
    return [r["observations"][plan]["total_ns"] for r in rows]


def headline(data, name, job):
    trial = rounds(data, name, job)
    samples = [totals(trial, p) for p in PLANS]
    memory, tree, resume, together = mids = list(map(median, samples))
    wins = sum(x > y for x, y in zip(*samples[:2]))
    return [LABELS[name], *(ms(n) for n in mids), ratio(memory, tree), ratio(resume, tree),
            ratio(together, tree), f"{wins}/8"]


def breakdown(data, name, job, plan):
    samples = [r["observations"][plan]["intervals_ns"] for r in rounds(data, name, job)]
    first = median(s[0] for s in samples)
    later = median(sum(s[1:16]) for s in samples)
    each = median(median(s[1:16]) for s in samples)
    exit_time = median(s[-1] for s in samples)
    totals_ns = [sum(s) for s in samples]
    return [LABELS[name], plan, *map(ms, (first, later, each, exit_time, min(totals_ns),
                                        max(totals_ns)))]


def report(data):
    print("# What if the next commit is unknown?\n")
    print("The main comparison is memory / tree. Both keep the Python worker "
          "and the latest file results alive. Memory asks Git for a fresh tree "
          "listing each time. Tree keeps Git open and remembers directory objects. "
          "Resume starts over with a local disk cache. Together alone knows all "
          "16 requests from the start. A ratio above one favors tree. Wins count "
          "rounds where tree beat memory.\n")
    print("Times are milliseconds on CPython 3.13.18 with Git 2.56.0 on one arm64 "
          "Mac. We divide medians of eight complete runs, excluding one warmup. "
          "The timer covers startup, every reply and shutdown. See the "
          "[design](PLAN.md), [raw data](results.json), [source hashes](sources.json) "
          "and [usage guide](README.md).\n")
    for job in JOBS:
        print("## " + TITLES[job] + "\n")
        table(["Project", "Memory", "Tree", "Resume", "Together", "Memory / tree",
               "Resume / tree", "Together / tree", "Wins"],
              [headline(data, name, job) for name in PROJECTS])
    print("## Work on one pass of either job\n")
    print("All methods return every selected path. The live workers perform the "
          "same checks. Tree uses one Git process, requests every commit object "
          "and rehashes all received bodies. The source and directory byte counts "
          "exclude commit bodies and Git framing. The directory peak counts "
          "distinct tree objects retained for one completed revision.\n")
    rows = []
    for name in PROJECTS:
        work = study.work(name)
        tree = work["tree"]
        counts = [sum(c[key] for c in tree) for key in
                  ("paths", "checks", "payload_bytes", "trees_read", "tree_bytes")]
        rows.append([LABELS[name], work["memory"][-1]["git_total"], tree[-1]["git_total"],
                     *(f"{x:,}" for x in counts), max(c["trees_held"] for c in tree)])
    table(["Project", "Memory Git launches", "Tree Git launches", "Paths", "Checks",
           "Source bytes", "Directory reads", "Directory bytes", "Directory peak"], rows)
    print("## First and later requests\n")
    print("The first reply includes worker startup. Each later interval begins "
          "as the parent receives the previous reply. For resume it includes the "
          "previous exit and the next launch. The last interval covers the final "
          "exit. The later total covers 15 replies, and the typical interval is "
          "the median of their medians within each run. Separate medians need "
          "not add to the total. Together receives all IDs at once, so we omit "
          "it from this latency comparison.\n")
    for job in JOBS:
        print("### " + TITLES[job] + "\n")
        table(["Project", "Method", "First", "Later total", "Typical interval",
               "Final exit", "Min total", "Max total"],
              [breakdown(data, name, job, plan) for name in PROJECTS
               for plan in ("memory", "tree", "resume")])
    print("## Measured rounds\n")
    print("The columns follow the method names regardless of execution order. "
          "These histories were known when the worker was designed. The numbers "
          "describe local source analysis, including complete output.\n")
    for name in PROJECTS:
        print("### " + LABELS[name] + "\n")
        rows = []
        for job in JOBS:
            for i, trial in enumerate(rounds(data, name, job), 1):
                vals = [ms(trial["observations"][p]["total_ns"]) for p in PLANS]
                rows.append(["Outlines" if job == "structure" else "Counts", i,
                             " → ".join(trial["order"]), *vals])
        table(["Job", "Round", "Order", "Memory", "Tree", "Resume", "Together"], rows)
    print("The [independent work calculation](counts/README.md) checks each "
          "revision separately. The recorded time also includes output and "
          "process overheads that a count of file checks cannot capture.")


def challenges(data):
    def reject(keys, value, seal=True):
        edited = deepcopy(data)
        tmp = edited
        for key in keys[:-1]:
            tmp = tmp[key]
        tmp[keys[-1]] = value
        if seal:
            edited["sha256"] = digest(encoded({k: v for k, v in edited.items() if k != "sha256"}))
        try:
            validate(edited)
        except ValueError:
            return
        raise ValueError(f"accepted a modified observation at {keys}")

    case = ["runs", "requests"]
    series = case + ["jobs", "structure"]
    row = series + ["rounds", 1]
    obs = row + ["observations", "tree"]
    reject(["sources", "worker.py"], "0" * 64)
    reject(["python"], "old")
    reject(["seed"], -1)
    reject(case + ["revisions", 0], "0" * 40)
    reject(series + ["snapshots", 2, 1], "0" * 64)
    reject(row + ["order"], list(PLANS) * 2)
    reject(obs + ["total_ns"], 0, seal=False)
    reject(obs + ["total_ns"], 1)
    reject(obs + ["intervals_ns", 2], True)
    reject(obs + ["work_sha256"], "0" * 64)
    reject(obs + ["snapshots_sha256"], "0" * 64)
    reject(obs + ["all", 0], 0)
    other = deepcopy(data)
    other["runs"]["requests"]["jobs"]["structure"]["rounds"][0]["observations"].clear()
    require(headline(data, "requests", "structure") == headline(other, "requests", "structure"),
            "warmup used in headline")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = read_restart(HERE / "results.json")
    validate(data)
    if args.check:
        challenges(data)
        print("Verified sources, recordings, warmup exclusion and 12 altered records.")
    else:
        report(data)
