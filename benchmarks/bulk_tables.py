"""Deterministic Markdown from verified bulk trial records."""

from collections import defaultdict
from math import exp, fsum, log

from edit_trials import twice_median


def line(*cells):
    print("| " + " | ".join(map(str, cells)) + " |")


def header(*names):
    line(*names)
    line("---", *(["---:"] * (len(names) - 1)))


def summarize(rows, methods, selected, field):
    # Each number is twice the median in ns. Work on integers through classification.
    values = {m: [twice_median(row, m, field) for row in rows] for m in methods}
    base = values[selected]
    header("Method", "Sum ms", "Sum ratio", "GM", "Min", "Max", "Wins", "Ties", "Losses")
    for name, times in values.items():
        ratios = [x / y for x, y in zip(times, base)]
        wins = sum(x > y for x, y in zip(times, base))
        ties = sum(x == y for x, y in zip(times, base))
        gm = exp(fsum(map(log, ratios)) / len(ratios))
        line(name, f"{sum(times)/2e6:.6f}", f"{sum(times)/sum(base):.4f}",
             f"{gm:.4f}", f"{min(ratios):.4f}", f"{max(ratios):.4f}",
             wins, ties, len(times) - wins - ties)
    print()


def section(study, data, selected):
    record = data["record"]
    env = record["runtime"]
    print(f"## {record['stage'].capitalize()} on CPython {env['python']}\n")
    print(f"{env['os']} {env['machine']}. Record SHA-256 {data['sha256']}.\n")
    rows = record["cases"]
    for field, label in enumerate(("Complete streams", "Construction through first reply")):
        print(f"### {label}\n")
        summarize(rows.values(), study.methods, selected, field)

    groups = defaultdict(list)
    for key in record["sequence"]:
        groups[key.split("/")[0]].append(rows[key])
    print("### Complete stream medians summed by group in ms\n")
    header("Group", "Streams", *study.methods)
    for group, cases in groups.items():
        line(group, len(cases),
             *(f"{sum(twice_median(row, m) for row in cases)/2e6:.6f}" for m in study.methods))

    print("\n### Every stream where another method was faster\n")
    print("Each cell lists all strictly faster methods, quickest first. A dash means none.\n")
    line("Stream", "Faster overall", "Faster through first reply")
    line("---", "---", "---")
    count = 0
    for key in record["sequence"]:
        faster = []
        for field in (0, 1):
            times = {m: twice_median(rows[key], m, field) for m in study.methods}
            labels = [m for m in sorted(times, key=times.get) if times[m] < times[selected]]
            faster.append(", ".join(labels) or "-")
        if faster != ["-", "-"]:
            line(key, *faster)
            count += 1
    if not count:
        line("None", "-", "-")
    print()


def render(study, records, pick):
    selected = pick["method"]
    print(f"# {study.name.capitalize()} with one fixed choice\n")
    print(f"The CPython 3.13 development choice was **{selected}**. "
          f"Its source SHA-256 is {pick['sha256']}.\n")
    print("Each stream contributes its median of eight measured passes after a warmup. "
          "Complete costs include construction, all calls and engine release with replies "
          "still held. First-reply costs include construction and one call.\n")
    print(f"All ratios divide the row method by {selected}. Above one favors {selected}. "
          "GM gives each stream equal weight. Min and max are individual stream ratios. "
          f"Wins and losses are strict comparisons from {selected}'s perspective before rounding.\n")
    print("Control repeats Whole on development and uses a separate specialist per application "
          "on test. The two seeds for an application share code. The selected engine saw "
          "development results, so the test streams are the transfer comparison. "
          "These local measurements carry no universal guarantee.\n")
    for data in records.values():
        section(study, data, selected)
