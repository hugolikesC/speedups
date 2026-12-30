"""Render checked latency observations, including every loss."""

import argparse
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from driver import GENERAL, METHODS, VERSIONS, read, verify


def comparison(values, codes, base, method):
    deltas = [(values[code][base], values[code][method]) for code in codes]
    ratio = sum(a for a, _ in deltas) / sum(b for _, b in deltas)
    score = [sum(a > b for a, b in deltas), sum(a == b for a, b in deltas),
             sum(a < b for a, b in deltas)]
    worst = max(codes, key=lambda c: values[c][method] / values[c][base])
    return ratio, " / ".join(map(str, score)), worst


def report():
    plan, runs = verify()
    cases = plan["cases"]
    labels = [job["code"] for job in cases if job["kind"] == "labels"]
    full = [job["code"] for job in cases if job["limit"] is None]
    prefix = [c for c in labels if c not in full]
    rooms = [job["code"] for job in cases if job["kind"] == "rooms"]
    text = [
        "# From process launch to the last byte",
        "",
        "[Precommitted questions](PLAN.md) · [Input and answer fingerprints](jobs.json) · "
        "[Python 3.13 timings](py313.json) · [Python 3.15 timings](py315.json)",
        "",
        "Every time includes starting the program, reading a file, ranking and collecting "
        "the output through a pipe until exit. A fresh process handles each request. "
        "The files were recently written. Installation, compilation and verification are "
        "outside the timer. All 5,292 launches returned the expected bytes with no errors.",
        "",
        "The 15 synthetic label files have 32,768 rows each. Values are unrounded medians "
        "of 18 launches per method and file, summed within each column and rounded for display. "
        "The three other requests use 4,096 rows and 12 launches each. Both builds ran on "
        "one Apple Silicon Mac. Results can differ on another machine.",
        "",
    ]
    ok_general, ok_standalone = [], []
    for v in VERSIONS:
        version = read(f"binaries{v}.json")["python"]
        values = {c: {m: median(times) for m, times in obs.items()} for c, obs in runs[v].items()}

        def total(m, codes=labels):
            return sum(values[c][m] for c in codes)

        control = min(GENERAL[:4], key=total)
        python = min(METHODS[:7], key=total)
        general = total(control) / total("Native")
        standalone = total(python) / total("Sortfile")
        within = total("EagerCLI") / total("Sortfile")
        ok_general.append(general >= 1.1)
        ok_standalone.append(standalone >= 1.5 and within >= 1.1)
        text += [
            f"## CPython {version}",
            "",
            f"The fastest fixed conventional control was {control}. Its total divided by "
            f"Native was **{general:.4f}×**. Across all seven Python commands, {python} "
            f"was fastest. Its total divided by Sortfile was **{standalone:.4f}×**. "
            f"With the runtime held fixed, EagerCLI divided by Sortfile was **{within:.4f}×**.",
            "",
            "| Command | All 15 files, ms | Full requests, ms | Prefix requests, ms |",
            "| --- | ---: | ---: | ---: |",
        ]
        for m in METHODS:
            text.append(f"| {m} | {total(m)/1e6:.5f} | {total(m, full)/1e6:.5f} | "
                        f"{total(m, prefix)/1e6:.5f} |")
        text += [
            "",
            "A ratio above one favors the contender. The weakest file has the smallest "
            "ratio in that comparison. Counts use unrounded medians.",
            "",
            "| Baseline | Contender | Baseline ÷ contender | Wins / ties / losses | Weakest file |",
            "| --- | --- | ---: | ---: | ---: |",
        ]
        pairs = [("Pairs", "Native"), (control, "Native"), (control, "Portable"),
                 ("Native", "File"), (control, "File"), ("Pairs", "Sortfile"),
                 (control, "Sortfile"), (python, "Sortfile"), ("EagerCLI", "Sortfile")]
        for base, method in dict.fromkeys(pairs):
            r, w, worst = comparison(values, labels, base, method)
            low = values[worst][base] / values[worst][method]
            text.append(f"| {base} | {method} | {r:.4f}× | {w} | {worst}, {low:.4f}× |")
        best = sum(min(values[c][m] for m in METHODS[:7]) for c in labels)
        text += [
            "",
            "Choosing the fastest Python command separately for each file in hindsight "
            f"would take {best/1e6:.5f} ms in total, {best/total('Sortfile'):.4f}× the "
            "Sortfile time. This ignores the cost of choosing.",
            "",
            "### Label file medians in milliseconds",
            "",
            "| Job | " + " | ".join(METHODS) + " |",
            "| --- |" + " ---: |" * len(METHODS),
        ]
        for code in labels:
            text.append(f"| [{code}](inputs/{code}.json) | " +
                        " | ".join(f"{values[code][m]/1e6:.5f}" for m in METHODS) + " |")
        text += [
            "",
            "### Room staffing medians in milliseconds",
            "",
            "At 512 rows the first room is complete. At 513 a single row from the second "
            "room is needed. The Scan column uses two stable passes for these jobs.",
            "",
            "| Job | " + " | ".join(GENERAL) + " |",
            "| --- |" + " ---: |" * len(GENERAL),
        ]
        for code in rooms:
            text.append(f"| {code} | " +
                        " | ".join(f"{values[code][m]/1e6:.5f}" for m in GENERAL) + " |")
        text.append("")
    text[4:4] = [
        f"**Native {'met' if all(ok_general) else 'missed'} the 1.10× target.** "
        f"**Sortfile {'met' if all(ok_standalone) else 'missed'} the combined target.** "
        "The standalone target requires 1.50× against the best fixed Python command and "
        "1.10× against the same executable doing all the label work eagerly. Each target "
        "must hold on both builds.",
        "",
    ]
    text += [
        "## Files",
        "",
        "| Job | Application | Primary profile | Arrival | Requested | Bytes in | Bytes out |",
        "| --- | --- | --- | --- | ---: | ---: | ---: |",
    ]
    for job in cases:
        k = "all" if job["limit"] is None else job["limit"]
        text.append(f"| {job['code']} | {job['title']} | {job['density']} | {job['order']} | "
                    f"{k} | {job['input_bytes']:,} | {job['output_bytes']:,} |")
    return "\n".join(text) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    rendered = report()
    if args.check:
        if args.check.read_bytes() != rendered.encode():
            raise SystemExit("Results differ")
        print("Rebuilt both tables and both decisions")
    else:
        print(rendered, end="")
