"""Verify the four records and emit Markdown tables to standard output."""
import argparse
from math import exp, fsum, log
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial
from trial import METHODS, COUNTERS, e, t


def table(headers, rows):
    print("| " + " | ".join(headers) + " |")
    print("|---|" + "---:|" * (len(headers) - 1))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def records():
    chosen = trial.fixed("test")
    host = None
    saved = {}
    for group in trial.SEEDS:
        previous = None
        for version in ("313", "315"):
            filename = f"{group}-{version}.json"
            data = t.read(HERE / filename)
            record = trial.verify(data)
            env = record["runtime"]
            t.need(record["stage"] == group and env["python"].startswith("3." + version[1:] + "."),
                   filename)
            machine = env["os"], env["machine"]
            t.need(host is None or host == machine, "different host labels")
            host = machine
            if filename == "development-313.json":
                t.need(trial.choice(data) == chosen, "development decision")
            content = {k: {f: v for f, v in item.items() if f != "ns"}
                       for k, item in record["cases"].items()}
            current = t.wire((content, record["sources"], record["choice"]))
            t.need(previous is None or previous == current, "different cases, answers or work")
            previous = current
            saved[filename] = record
    return chosen, host, saved


def contrast(rows, method, base):
    pairs = [(v[base], v[method]) for v in rows]
    gains = [x / y for x, y in pairs]
    geometric = exp(fsum(log(g) for g in gains) / len(gains))
    wins = sum(x > y for x, y in pairs)
    losses = sum(x < y for x, y in pairs)
    ratio = sum(x for x, _ in pairs) / sum(y for _, y in pairs)
    return [method, base, f"{ratio:.4f}", f"{geometric:.4f}", wins, len(pairs) - wins - losses,
            losses, f"{min(gains):.4f}", f"{max(gains):.4f}"]


def ns(twice):
    return f"{twice//2:,}" + (".5" if twice % 2 else "")


def render(chosen, host, records):
    winner = chosen["method"]
    totals, comparisons, losses, details = [], [], [], []
    sizes, work, metrics = [], [], []
    for filename, record in records.items():
        stage = record["stage"]
        runtime = record["runtime"]["python"]
        cases = record["cases"]
        if runtime.startswith("3.13."):
            volume = sum(c["total_bytes"] for c in cases.values())
            for label in METHODS:
                sums = [sum(c["work"][label][k] for c in cases.values()) for k in COUNTERS]
                work.append([stage, label, *(f"{n:,}" for n in sums), f"{sums[1]/volume:.4f}"])
            for key, item in sorted(cases.items()):
                sizes.append([stage, key, item["documents"], f"{item['total_bytes']:,}",
                              f"{item['max_bytes']:,}"])
                metrics.append([stage, key, *[" / ".join(str(item["work"][m][k]) for k in COUNTERS)
                                               for m in METHODS]])
        for field, cost in enumerate(("Full", "First")):
            rows = {key: {m: e.twice_median(item, m, field) for m in METHODS}
                    for key, item in cases.items()}
            totals.append([stage, f"[{runtime}]({filename})", cost,
                           *(f"{sum(r[m] for r in rows.values())/2e6:,.5f}" for m in METHODS)])
            pairs = [(m, "Whole") for m in METHODS[1:]] + [(winner, "Positional")]
            if stage == "test":
                pairs.append((winner, "Control"))
            for method, base in pairs:
                comparisons.append([stage, runtime, cost, *contrast(rows.values(), method, base)])
            for key, row in sorted(rows.items()):
                details.append([stage, runtime, cost, key, *(ns(row[m]) for m in METHODS)])
                if field == 0:
                    faster = [m for m in METHODS if row[m] < row[winner]]
                    if faster:
                        losses.append([stage, runtime, key, ", ".join(faster)])

    print("# Reusing work from complete byte snapshots\n")
    print(f"The [decision](choice.json) selected **{winner}** from T through X using full development "
          "medians on CPython 3.13. Selection used exact integer products. The test groups retain "
          f"that choice on both runtimes. The recorded platform labels are {host[0]} and {host[1]}.\n")
    print("Each stream receives entire snapshots without edit positions. Full spans construction, "
          "all answers and engine release. First spans construction through the first answer and "
          "is already included in Full. One warm pass is excluded. Both summaries use the middle "
          "pair of eight balanced passes. Development Control is another independent invocation "
          "of Whole. Test Control is specific to each application.\n")
    print("## Sums of stream medians in milliseconds\n")
    table(["Group", "CPython", "Cost", *METHODS], totals)
    print("## Paired comparisons\n")
    print("Ratios divide baseline by method, so larger than one favors Method. Sum divides the "
          "group totals. Geo weights each stream equally. Wins and losses use unrounded medians. "
          "The range is over individual streams. The two seeds of a program share its design.\n")
    table(["Group", "CPython", "Cost", "Method", "Base", "Sum", "Geo", "Wins", "Ties",
           "Losses", "Min", "Max"], comparisons)
    print(f"## Full streams with at least one strict improvement over {winner}\n")
    if losses:
        table(["Group", "CPython", "Stream", "Faster methods"], losses)
    else:
        print("No strictly faster alternative in these records.\n")
    print("## Callback totals outside timing\n")
    print("Both runtimes agree. Scanned / supplied counts only bytes handed to the callback. "
          "Locating changes, comparing snapshots and specialist work can bypass that callback.\n")
    table(["Group", "Method", "Scans", "Bytes scanned", "Merges", "Scanned / supplied"], work)
    print("## Individual medians in nanoseconds\n")
    table(["Group", "CPython", "Cost", "Stream", *METHODS], details)
    print("## Stream sizes\n")
    table(["Group", "Stream", "Documents", "Bytes supplied", "Largest document"], sizes)
    print("## Scans / bytes scanned / merges per stream\n")
    table(["Group", "Stream", *METHODS], metrics)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    render(*records())
