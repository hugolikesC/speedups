"""Rebuild the scalar timing tables and verify all inputs without compiling."""
from __future__ import annotations

import argparse
from statistics import median

import compare as study
from sequence_report import ms, table
from compare import t


def ratios(values, name, reference="Best"):
    theirs, ours = 0, 0
    cases = []
    for times in values.values():
        theirs += times[reference]
        ours += times[name]
        cases.append(times[reference]/times[name])
    return [f"{theirs/ours:.3f}×", sum(r > 1 for r in cases), sum(r <= 1 for r in cases),
            f"{min(cases):.3f}×", f"{median(cases):.3f}×", f"{max(cases):.3f}×"]


def costs(data, index):
    rows = {}
    baseline = ("Fast", "Whole") if data["group"] == "apps" else ("Special", "Whole", "Unchanged")
    for k, case in data["cases"].items():
        r = case["rounds"][1:]
        t.need(len(r) == 8, "round count")
        row = {m: median(x["ns"][m][index] for x in r) for m in study.methods(data["group"])}
        row["Best"] = min(row[m] for m in baseline)
        rows[k] = row
    return rows


def load(group):
    pairs, info = [], None
    for tag in ("313", "315"):
        path = group + "-" + tag + ".json"
        data = study.verify(t.read(study.HERE / path))
        t.need(data["group"] == group and data["implementation"] == "CPython"
               and data["python"].startswith("3." + tag[1:] + "."), "version")
        current = {key: c["info"] for key, c in data["cases"].items()}
        t.need(info is None or current == info, "different inputs")
        info = current
        pairs.append((path, data))
    return pairs


def report(group):
    runs = load(group)
    methods = study.methods(group)
    if group == "apps":
        print("## Hand-written calculations and complete replies\n")
        print("Fast and Whole are the [matched direct controls](../matched/PLAN.md). "
              "Best takes their lower median in each cell. Checked, Trusted, Template and "
              "Native all use the hand-written calculation. Graph and GraphNative use "
              "EditGraph with checked FixedRows and the extension respectively. All timings "
              "cover construction, processing prepared input edits and returning every byte.\n")
    else:
        if group == "views":
            print("## Dashboard views of project histories\n")
            print("Each [dashboard](../package/real/README.md) is a projection of recorded "
                  "public data. Inputs are already prepared. Special repeats Whole in this "
                  "table. The current and history views have different widths and change rates.\n")
        else:
            print("## New applications with independent formatters\n")
            print("Special is the writer provided by each application. It can exploit "
                  "the exact local schema and cache previous pieces. The other methods use "
                  "the same implementation on all cases. Every input is a complete tuple.\n")
        print("Whole formats all fields together. Unchanged can reuse the last complete "
              "answer. Best takes the lowest median among Special, Whole and Unchanged per "
              "stream and window in hindsight. Checked and Trusted are the [package]"
              "(../../../docs/fixed.md) with and without scalar validation. Template and "
              "Quick are the checked and trusted [experimental Python paths](template/README.md). "
              "Native is the [C extension](native/README.md) including scalar validation.\n")
    info = [r["info"] for r in runs[0][1]["cases"].values()]
    frames = sum(v["frames"] for v in info)
    nbytes = sum(v["bytes"] for v in info)
    print(f"Each method returns {frames:,} complete documents across {len(info)} streams, "
          f"totalling {nbytes:,} bytes for one pass.\n")
    total, comparison, start, stream = [], [], [], []
    for path, data in runs:
        version = data["python"]
        label = f"[{version}]({path})"
        setup = data["build"]
        start.append([label, ms(setup["build_ns"]), ms(setup["load_ns"])])
        for i, window in ((1, "Full"), (0, "First")):
            values = costs(data, i)
            if i:
                stream.append((version, values))
            total.append([label, window,
                          *(ms(sum(r[p] for r in values.values())) for p in (*methods, "Best"))])
            for m in methods:
                if m not in ("Whole", "Unchanged", "Special", "Fast"):
                    comparison.append([version, window, m, *ratios(values, m)])
            if group == "apps":
                comparison.append([version, window, "Graph / GraphNative",
                                   *ratios(values, "GraphNative", "Graph")])
    print("### Sums of per-stream medians in ms\n")
    table(["CPython", "Clock", *methods, "Best"], total)
    print("### Relative to Best\n")
    print("Overall divides the sum for Best by the sum for each method, except when the "
          "comparison names both methods. Ratios over one favor the listed method or the "
          "denominator. Ties count as no win. Min, middle and max use individual ratios.\n")
    table(["CPython", "Clock", "Method", "Overall", "Wins", "No win", "Min", "Middle", "Max"],
          comparison)
    print("### Outside the timing window\n")
    print("Build and load are individual observations in ms, recorded once per process. "
          "Load covers opening that new binary and resolving the entry point. For a "
          "one-off run compare these absolute costs with the total savings.\n")
    table(["CPython", "Build", "Load"], start)
    for version, rows in stream:
        print(f"### Full streams on CPython {version}\n")
        results = []
        for k, r in sorted(rows.items()):
            dest = ("../" if group == "apps" else "") + k[0] + "/README.md"
            label = k if group == "views" else f"[{k}]({dest})"
            results.append([label, *(ms(r[m]) for m in methods), f'{r["Best"]/r["Native"]:.3f}×'])
        table(["Stream", *methods, "Best / Native"], results)
    if group != "apps":
        print("### Input sizes and change frequency\n")
        print("Changed counts unequal input slots across consecutive frames. Equal counts "
              "fully identical consecutive tuples. Neither includes the initial frame.\n")
        entries = runs[0][1]["cases"]
        table(["Stream", "Fields", "Frames", "Changed", "Equal", "Total bytes"],
              [[key, *(f'{case["info"][k]:,}' for k in ("width", "frames", "changed", "same", "bytes"))]
               for key, case in sorted(entries.items())])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transfer", action="store_true")
    args = parser.parse_args()
    print("# " + ("Familiar applications and recorded project dashboards" if args.transfer else
                  "Fixed-label JSON against independently written specialists") + "\n")
    print("The [design](PLAN.md) uses one excluded warmup and eight balanced rounds per "
          "stream. Each cell uses a median of those rounds. Clocks include fresh writer "
          "construction and every returned byte. Full includes the initial reply, all "
          "later replies and writer release. First includes setup through the first reply. "
          "The binary is already loaded. Timings describe one host.\n")
    if args.transfer:
        report("apps")
        report("views")
    else:
        report("test")
    print("The [measurement code](compare.py) compares every byte to a full reference "
          "outside the clock. Regenerating this table verifies saved source digests, inputs, "
          "reference replies, trial orders and clocks. Use its --replay option with a "
          "compiler to run all methods again.")


if __name__ == "__main__":
    main()
