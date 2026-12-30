"""Audit and summarize the anonymized observations. Makes no requests."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import accumulate
from pathlib import Path
from statistics import median
from math import ceil
import argparse
import heapq
import json

HERE = Path(__file__).resolve().parent
DESIGN = {
    "Index": [4, 16, 2, 24, 8, 1, 32, 12, 12, 32, 1, 8, 24, 2, 16, 4, 48],
    "Test": [12, 20, 16, 24, 24, 16, 20, 12],
    "Review": [20, 24, 24, 20, 20, 24, 24, 20],
}
COLUMNS = ("Index", "Test", "Review batch", "Review queue")
SCHEDULE = [(k, i, w) for k, seq in DESIGN.items() for i, w in enumerate(seq, 1)]


def load_records():
    data = (HERE / "observations.json").read_bytes()
    assert sha256(data).hexdigest() == (HERE / "observations.sha256").read_text().split()[0]
    rows = json.loads(data)
    assert [(r["task"], r["number"], r["workers"]) for r in rows] == SCHEDULE
    for r in rows:
        name, i, width = r["task"], r["number"], r["workers"]
        jobs = r["jobs"]
        r["mode"] = name
        need = width
        if name == "Test":
            need = 30
        if name == "Review":
            need = 40 if 3 <= i <= 6 else width
            r["mode"] = "Review queue" if need == 40 else "Review batch"
        assert type(jobs) is list and len(jobs) == need
        assert 0 < r["setup"] <= jobs[0][0] < r["elapsed"]
        assert type(r["pressure"]) is int and r["pressure"] in (1, 2)
        assert type(r["swap"]) is int and 0 <= r["swap"] < 1024**2
        r["pass"] = 3 if name == "Index" and i == 17 else 1 + (i > len(DESIGN[name])//2)
        events, adopted = [], Counter()
        handoffs, durations = [], []
        last_sent = 0
        for n, (sent, begin, end, ok, gap) in enumerate(jobs):
            assert all(type(t) is int for t in (sent, begin, end, ok))
            assert last_sent <= sent <= begin < end <= r["elapsed"]
            assert ok in (0, 1)
            last_sent = sent
            if n < width:
                assert gap is None
            else:
                assert type(gap) is int and 0 <= gap < sent
                # Rounding the two timestamps and the difference separately
                # can change the inferred previous completion by one microsecond.
                q = sent - gap
                chosen = next(x for x in (q, q-1, q+1) if adopted[x])
                adopted[chosen] -= 1
                handoffs.append(gap)
            adopted[end] += 1
            events.extend(((begin, 1), (end, -1)))
            durations.append(end-sent)
        overlap = list(accumulate(sign for _, sign in sorted(events)))
        assert min(overlap) >= 0 and overlap[-1] == 0 and max(overlap) <= width
        assert sum(adopted.values()) == width and len(handoffs) == len(jobs)-width
        r["peak"] = max(overlap)
        r["good"] = sum(x[3] for x in jobs)
        r["gaps"] = handoffs
        r["durations"] = durations
        r["t90"] = sorted(x[2] for x in jobs)[ceil(len(jobs)*.90)-1]
        r["barrier"] = sum(max(durations[i:i+width]) for i in range(0, len(durations), width))
        heap = [0] * width
        for t in durations:
            heapq.heapreplace(heap, heap[0]+t)
        r["dispatch"] = max(heap)
    assert sum(len(r["jobs"]) for r in rows) == 734
    assert sum(len(r["gaps"]) for r in rows) == 168
    return rows


def summary(rows):
    result = {}
    for mode in COLUMNS:
        sets = defaultdict(list)
        for r in rows:
            if r["mode"] == mode:
                sets[r["workers"]].append(r)
        out = {}
        for w, group in sorted(sets.items()):
            assert [r["pass"] for r in group] == ([3] if w == 48 else [1, 2])
            n = sum(len(q["jobs"]) for q in group)
            ok = sum(q["good"] for q in group)
            elapsed = sum(q["elapsed"] for q in group)
            setup_total = sum(q["setup"] for q in group)
            rates = [q["good"] * 60e6 / q["elapsed"] for q in group]
            swap = max(q["swap"] for q in group)
            out[w] = dict(rate=ok * 60e6 / elapsed, ok=ok, n=n, elapsed=elapsed, rates=rates,
                          swap=swap, peak=max(q["peak"] for q in group),
                          setup_total=setup_total, setup=setup_total/len(group),
                          qualifies=(len(group) == 2 and ok >= .95 * n))
        result[mode] = out
    return result


def choose(by_mode):
    rates = [{w:item["rate"] for w, item in table.items() if item["qualifies"]}
             for table in by_mode]
    common = set.intersection(*map(set, rates))
    keep = {w:min(table[w]/max(table.values()) for table in rates) for w in sorted(common)}
    return max(keep, key=keep.get), min(w for w in keep if keep[w] >= .9 * max(keep.values())), keep


def timing_split(data):
    """Separate the two recorded time intervals, without simulating new jobs."""
    lines = [
        "## How much time went into setup?", "",
        "Each row sums both runs except the single exploratory run at 48. "
        "Setup ends just before the first dispatch. The rest includes dispatch, waiting for "
        "every reply and checking the results. The final column divides the accepted count "
        "by that remaining interval. The main comparison above uses the whole clock.", "",
        "| Work | Active | Valid | Setup s | Rest s | Total s | Valid/min overall | Valid/min after setup |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for mode, table in data.items():
        for width, entry in table.items():
            total, setup, ok = entry["elapsed"], entry["setup_total"], entry["ok"]
            rest = total - setup
            lines.append(f"| {mode} | {width} | {ok} | {setup/1e6:.3f} | {rest/1e6:.3f} | "
                         f"{total/1e6:.3f} | {ok*60e6/total:.2f} | {ok*60e6/rest:.2f} |")

    def difference(mode):
        a, b = data[mode][20], data[mode][24]
        assert a["ok"] == b["ok"]
        setup = b["setup_total"] - a["setup_total"]
        rest = (b["elapsed"] - a["elapsed"]) - setup
        return a["ok"], setup/1e6, rest/1e6

    proposals, start, after = difference("Test")
    reviews, prep, remaining = difference("Review queue")
    assert start > 0 and after > 0 and prep > -remaining > 0
    lines += [
        "",
        f"**Queues of 30.** Across {proposals} proposals, 20 workers spent {start:.2f} seconds less "
        f"on setup and {after:.2f} seconds less on the rest. Both intervals favored 20.",
        "",
        f"**Queues of 40.** Across {reviews} reviews, 20 workers finished {prep+remaining:.2f} seconds "
        f"earlier overall. They saved {prep:.2f} seconds on setup. After setup, 24 workers "
        f"finished {-remaining:.2f} seconds earlier in total. The faster group changed between passes.",
        "",
        "If a group is already available, measure the next queue before resizing it. "
        "Subtracting elapsed setup time cannot show how a reused group would perform. "
        "The recorded intervals also cannot distinguish client, network and service delays.",
        "",
    ]
    return lines


def report(rows):
    data = summary(rows)
    lines = ["# How many jobs finished per minute?", "",
             "[Question and protocol](PLAN.md) · [How to read the data](README.md) · "
             "[Observations](observations.json)", "",
             "Rates count responses passing the stated mechanical checks. "
             "Every run includes preparation and the slowest response. "
             "Combined rates divide the total passing count by the total elapsed time. "
             "Setup is mean preparation per run. Swap is the largest observed system-wide "
             "increase in swap-out during any run in that row.", ""]
    for name, table in data.items():
        lines += ["## " + name, "",
                  "| Active | Pass 1 | Pass 2 | Combined | Valid | Setup s | Peak | Swap MiB |",
                  "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for w, x in table.items():
            first, *second = x["rates"]
            second = f"{second[0]:.2f}" if second else "—"
            lines.append(f"| {w} | {first:.2f} | {second} | {x['rate']:.2f} | "
                         f"{x['ok']}/{x['n']} | {x['setup']/1e6:.2f} | {x['peak']} | {x['swap']/1024:.1f} |")
        best, choice, _ = choose([table])
        passes = [max((w for w, x in table.items() if x["qualifies"]),
                      key=lambda w:table[w]["rates"][i]) for i in range(2)]
        lines += ["", f"Fastest combined count **{best}**. Smallest within 10% **{choice}**. "
                  f"Pass winners {passes[0]} and {passes[1]}.", ""]
    low = {w:r for w, r in data["Index"].items() if r["qualifies"] and
           all(t["swap"] < 128*1024 and t["pressure"] == 1
               for t in rows if t["mode"] == "Index" and t["workers"] == w)}
    safe = choose([low])[0]
    lines += timing_split(data)
    lines += ["## A shared setting", "",
              f"Under the original normal-pressure criterion, the fastest eligible "
              f"Index group had {safe} workers at {low[safe]['rate']:.2f} per minute.", "",
              "Each number is the lower share of the fastest qualifying rate retained "
              "across the two named workloads. Only counts tested twice in both can compete. "
              "The initial and follow-up comparisons have different sets of eligible counts.", "",
              "| Comparison | Active | Lower share |", "| --- | ---: | ---: |"]
    for title, names in (("Original", COLUMNS[:2]), ("Review", COLUMNS[2:])):
        best, choice, shares = choose([data[m] for m in names])
        for n, share in shares.items():
            lines.append(f"| {title} | {n} | {share:.1%} |")
    check = sum(x["good"] for x in rows)
    count = sum(len(x["jobs"]) for x in rows)
    lines += ["", f"Across the 33 runs, {check} of {count} outputs passed. "
              "The 48-worker run was exploratory. Only one run used it. "
              "The single pilot that exercised the collection procedure is excluded.", "",
              "## Completion times and scheduling", "",
              "Times include setup. The 90% column measures when that fraction of "
              "responses had arrived, including responses that later failed a format check. "
              "The last two columns are simulated, using the same observed task durations "
              "without startup or new contention. They compare waiting for a whole block with "
              "assigning the next task to the first free worker. These are not causal estimates.", "",
              "| Work | Run | Active | 90% s | All s | Block replay s | Refill replay s |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        left = f"| {r['mode']} | {r['number']} | {r['workers']} | {r['t90']/1e6:.2f} | {r['elapsed']/1e6:.2f} |"
        lines.append(left + (f" {r['barrier']/1e6:.2f} | {r['dispatch']/1e6:.2f} |" if r["gaps"] else " — | — |"))
    lines.append("")
    for m in ("Test", "Review queue"):
        gaps = [gap for r in rows if r["mode"] == m for gap in r["gaps"]]
        lines.append(f"* {m} involved {len(gaps)} handoffs. Median dispatch gap {median(gaps)/1000:.3f} ms.")
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("verify", "report"))
    args = parser.parse_args()
    text = report(load_records())
    if args.action == "report":
        print(text, end="")
    else:
        assert text.encode() == (HERE / "RESULTS.md").read_bytes()
        print("Reproduced the 33 runs and the decisions from 734 assignments.")
