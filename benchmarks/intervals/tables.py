"""Render only records that compare.py checked against their original studies."""

from math import exp, fsum, log

from edit_trials import twice_median

CONTROLS = ("Direct", "Basic", "Chosen")


def line(*cells):
    print("| " + " | ".join(map(str, cells)) + " |")


def stats(rows, method, field):
    """Sums are in ms. Ratios divide the control cost by the generic cost."""
    control = [twice_median(r, method, field) for r in rows]
    generic = [twice_median(r, "Generic", field) for r in rows]
    pairs = list(zip(control, generic, strict=True))
    ratios = [c/g for c, g in pairs]
    wins = sum(c > g for c, g in pairs)
    ties = sum(c == g for c, g in pairs)
    return (sum(control)/2e6, sum(generic)/2e6, sum(control)/sum(generic),
            exp(fsum(map(log, ratios))/len(rows)), min(ratios), max(ratios),
            wins, ties, len(rows) - wins - ties)


def section(data):
    record = data["record"]
    groups = record["groups"]
    env = record["runtime"]
    print(f"## {record['stage'].capitalize()} on CPython {env['python']}\n")
    print(f"{env['os']} {env['machine']}. Record SHA-256 {data['sha256']}.\n")
    line("Family", "Chosen", "Prior record SHA-256")
    line("---", "---", "---")
    rows = {}
    all_rows = {}
    for family in record["families"]:
        ref = groups[family]["reference"]
        line(family, ref["choice"]["method"], ref["prior_sha256"])
        rows[family] = [groups[family]["cases"][name] for name in ref["sequence"]]
        all_rows.update((f"{family}/{name}", row)
                        for name, row in zip(ref["sequence"], rows[family], strict=True))
    rows["All"] = list(all_rows.values())
    for field, label in enumerate(("Complete streams", "Construction through first reply")):
        print(f"\n### {label}\n")
        line("Family", "Control", "Control ms", "Generic ms", "Sum ratio", "GM",
             "Min", "Max", "Wins", "Ties", "Losses")
        line("---", "---", *(["---:"] * 9))
        for family, items in rows.items():
            for method in CONTROLS:
                metrics = stats(items, method, field)
                line(family, method, *(f"{x:.6f}" for x in metrics[:2]),
                     *(f"{x:.4f}" for x in metrics[2:6]), *metrics[6:])

    print("\n### Every strict loss\n")
    print("Cells list faster controls and their time divided by Generic. "
          "A dash means none. Classification uses unrounded medians.\n")
    line("Stream", "Faster overall", "Faster through first reply")
    line("---", "---", "---")
    count = 0
    for name, item in all_rows.items():
        cells = []
        for field in (0, 1):
            g = twice_median(item, "Generic", field)
            costs = [(twice_median(item, m, field), m) for m in CONTROLS]
            cells.append(", ".join(f"{m} {x/g:.4f}" for x, m in sorted(costs) if x < g) or "-")
        if cells != ["-", "-"]:
            line(name, *cells)
            count += 1
    if not count:
        line("None", "-", "-")
    print()


def render(records):
    print("# One interval engine across three families\n")
    print("Direct uses Whole. Basic uses each family's simple baseline. Chosen is the "
          "family's fixed CPython 3.13 development selection. All four methods were "
          "measured again on the same inputs. Prior timings never enter these ratios.\n")
    print("The ms columns sum stream medians after one warmup and eight measured passes. "
          "Ratios divide control time by Generic time. Above one favors Generic. "
          "GM weights streams equally. Min, max and strict wins, ties and losses use "
          "individual streams from Generic's perspective.\n")
    print("Complete costs cover construction, all requests and release while replies "
          "are held. The first checkpoint includes construction and one answer. "
          "Development streams were already available. The test comparison uses the "
          "separate application streams. Two seeds share each application's code. "
          "Neither split guarantees a gain on different workloads or hardware.\n")
    for data in records:
        section(data)
