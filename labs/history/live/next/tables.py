"""Recompute the live Git stress comparison from all recorded sessions."""
import argparse
from statistics import median

from trials import ALL, HERE, PLANS, jobs, read, require, verify
from trace import verify as verify_trace


def table(headers, rows):
    print("| " + " | ".join(headers) + " |")
    print("|---|" + "---:|" * (len(headers) - 1))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def ms(value):
    return f"{value / 1e6:,.2f}"


def data_rows(data):
    for name in ALL:
        for job in jobs(name):
            runs = data["runs"][name]["jobs"][job][1:]
            values = {p: [r["results"][p]["total_ns"] for r in runs] for p in PLANS}
            totals = {p: median(v) for p, v in values.items()}
            first = {p: median(r["results"][p]["intervals_ns"][0] for r in runs) for p in PLANS}
            wins = [sum(a < b for a, b in zip(values[p], values[q], strict=True))
                    for p, q in (("tree", "memory"), ("stream", "tree"), ("fused", "tree"))]
            yield name, job, totals, first, wins


def render(data, traces):
    print("# Full-reply time and traced allocation\n")
    print(f'{data["implementation"]} {data["python"]} on {data["system"]} {data["machine"]}, '
          f'{data["git"]}. The [protocol](PLAN.md) counts launch, one complete reply per '
          'commit, and shutdown. Each cell takes a median over eight measured sessions. '
          'One earlier pass is excluded. All times are milliseconds.\n')
    print("## Whole session\n")
    print("The first five rows use eight requests each. The project windows use sixteen. "
          "The final two columns divide the tree median by the new worker median. "
          "Values below 1 mean the new worker took longer.\n")
    rows = list(data_rows(data))
    table(["History and task", *PLANS, "Tree / stream", "Tree / fused"],
          ([name + " " + job, *(ms(t[p]) for p in PLANS),
            f'{t["tree"] / t["stream"]:.3f}×', f'{t["tree"] / t["fused"]:.3f}×']
           for name, job, t, _, _ in rows))
    print("## First reply, including launch\n")
    table(["History and task", *PLANS],
          ([name + " " + job, *(ms(first[p]) for p in PLANS)]
           for name, job, _, first, _ in rows))
    print("## Faster whole sessions out of eight\n")
    print("Compare workers within a round on the same history. Repeated rounds share "
          "the machine, input and filesystem caches.\n")
    table(["History and task", "Tree over memory", "Stream over tree", "Fused over tree"],
          ([name + " " + job, *wins] for name, job, _, _, wins in rows))
    print("## Separate traced runs on the transfer history\n")
    print("Peak traced Python bytes during eight requests, processing 32 × 4 MiB each time. "
          "Includes worker cleanup. Excludes startup, Git's allocations, OS buffers and "
          "the parent. These numbers measure Python allocations in the worker, so "
          "they cannot establish a process-wide or system-wide memory reduction.\n")
    peaks = {p: [r["peak_bytes"] for group in traces["rounds"] for r in group
                 if r["plan"] == p] for p in PLANS}
    table(["Method", "Run 1", "Run 2", "Run 3", "Median MiB", "Tree / method"],
          ([p, *(f"{v:,}" for v in peaks[p]), f"{median(peaks[p]) / 2**20:.3f}",
            f'{median(peaks["tree"]) / median(peaks[p]):.2f}×'] for p in PLANS))
    print("Recorded [worker clocks](results.json), [allocation peaks](peaks.json), "
          "[stress inputs](fixtures.json) and [source digests](sources.json).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data, traces = read(HERE / "results.json"), read(HERE / "peaks.json")
    verify(data)
    verify_trace(traces)
    for key in ("python", "implementation", "system", "machine", "git"):
        require(traces[key] == data[key], "different measurement environment")
    if args.check:
        print("Verified 468 worker sessions and 12 allocation traces.")
    else:
        render(data, traces)
