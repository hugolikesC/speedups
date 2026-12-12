"""Verify every input and regenerate the change-listing and chunk tests."""
import argparse
from statistics import median

import resident
from experiment import ALL, GROUPS, HERE, METHODS, jobs, read, require, verify


def load():
    recordings = {}
    for group in (*GROUPS, "trace"):
        data = read(HERE / (group + ".json"))
        verify(data, group)
        recordings[group] = data
    rss = read(HERE / "resident.json")
    resident.verify(rss)
    for field in ("python", "implementation", "git", "system", "machine"):
        require(all(d[field] == rss[field] for d in recordings.values()), "inconsistent environment")
    runs = {name: info for group in GROUPS for name, info in recordings[group]["runs"].items()}
    require(set(runs) == set(ALL), "missing sessions")
    return runs, recordings["trace"]["traces"], rss


def table(head, rows):
    print("| " + " | ".join(head) + " |")
    print("|---|" + "---:|" * (len(head) - 1))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def stats(runs, name, job):
    rows = runs[name]["jobs"][job][1:]
    totals, first, wins = {}, {}, {}
    for p in METHODS[job]:
        total = [r["results"][p]["total_ns"] for r in rows]
        totals[p] = median(total)
        first[p] = median(r["results"][p]["intervals_ns"][0] for r in rows)
        wins[p] = sum(t < r["results"]["tree"]["total_ns"] for t, r in zip(total, rows, strict=True))
    return totals, first, wins


def render(runs, traces, rss):
    print("# Small buffers and fewer directory reads\n")
    print(f'{rss["implementation"]} {rss["python"]}, {rss["system"]} {rss["machine"]}, '
          f'{rss["git"]}. Each timed case includes startup, a full response after every '
          "request and shutdown. One warm pass precedes eight balanced rounds. This is "
          "a [follow-up](PLAN.md) on known inputs. The transfer history has 256 distinct "
          "four-MiB files across eight commits. The remaining generated histories also "
          "have eight requests. Each project history has sixteen.\n")
    print("## Memory on the 1 GiB transfer\n")
    print("Three fresh sessions per method, separate from timing. Tracing measures "
          "Python allocations from the first input through cleanup. The independent "
          "resident measurements include the interpreter and startup. The worker "
          "and its Git children can peak at different instants. Keep the columns "
          "separate. These figures do not measure aggregate system memory.\n")
    rows = []
    for method in resident.PLANS:
        samples = [r for run in rss["runs"] for r in run if r["plan"] == method]
        values = [r["peak_bytes"] for run in traces for r in run if r["plan"] == method]
        rows.append([method, f"{median(values):,.0f}" if values else "—",
                     *(f'{median(r[k] for r in samples) * rss["scale"] / 2**20:.3f}'
                       for k in ("worker", "children"))])
    table(["Worker", "Peak traced bytes", "Worker peak MiB", "Git child peak MiB"], rows)
    print("Medians of the high-water marks. The [previous trace](../RESULTS.md) covers "
          "the two blank cells in separate runs. The [resident probe](resident.py) "
          "checks the units by touching 64 MiB in a separate interpreter.\n")
    for job, methods in METHODS.items():
        names = [n for n in ALL if job in jobs(n)]
        print("## " + ("Line, byte and tab counts" if job == "lines" else "Python outlines") + "\n")
        print("Whole-session medians in milliseconds. The final column divides the tree "
              "median by the last method's median. Below 1 means that method lost.\n")
        values = {name: stats(runs, name, job) for name in names}
        rows = []
        for name, (totals, _, _) in values.items():
            rows.append([name, *(f"{totals[p] / 1e6:,.2f}" for p in methods),
                         f'{totals["tree"] / totals[methods[-1]]:.3f}×'])
        table(["History", *methods, "Tree / " + methods[-1]], rows)
        print("First-reply medians in milliseconds, including worker startup.\n")
        table(["History", *methods],
              ([name, *(f"{times[p] / 1e6:,.2f}" for p in methods)]
               for name, (_, times, _) in values.items()))
        print("Faster whole sessions than tree out of eight, paired within each round.\n")
        table(["History", *methods[1:]],
              ([name, *(wins[p] for p in methods[1:])] for name, (_, _, wins) in values.items()))
    print("Raw records include " + ", ".join(f"[{g}]({g}.json)" for g in GROUPS)
          + ", [traced allocations](trace.json) and [resident memory](resident.json).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    results = load()
    if args.check:
        print("Verified 468 timing sessions, 12 allocation traces and 18 resident measurements.")
    else:
        render(*results)
