"""Recompute selection and matched UTF-8 writer comparisons from the archived trials."""
from statistics import median

import compare as s
from sequence_report import ms, table


def micros(n):
    return f"{n / 1000:,.3f}"


def ratio(value):
    return f"{value:.3f}×"


def main():
    winner = s.selection("sealed")["selected"]
    s.t.need(winner == "Joint", "choice")
    print("# Checked UTF-8 object writers on ordinary dictionaries\n")
    print("The [development choice](CHOICE.md) fixed Joint before the ten streams in "
          "[sealed](sealed/README.md) were opened. The [protocol](RESUMPTION.md) classifies "
          "the [documents](documents/README.md) and [scale](scale/scale.py) groups as public "
          "diagnostics. The first group has five synthetic designs, two seeds each and "
          "one author. Each export is measured once as a full stream per pass.\n")
    print("The sum for orjson on the ten additional streams was sensitive to a few long "
          "rounds. See the [18-process comparison](repeat/RESULTS.md) for a more stable "
          "estimate on freshly decoded objects, warm objects and a complete decode and "
          "encode pass. All trials used one arm64 Mac.\n")
    print("Each method gets the same ordinary dictionary per call. Every output is "
          "insertion-ordered compact UTF-8 without a final line break. The checked methods "
          "accept only exact dictionaries with string keys and scalar string, signed 64-bit "
          "integer, boolean or null values. A is the 0.16 implementation. Direct orjson "
          "3.13.0 returns bytes. The configured standard encoder and UltraJSON 5.13.0 "
          "include conversion to UTF-8. Libraries support broader data types.\n")
    print("Each run starts with loaded code and a fresh binding. Full includes all "
          "replies and writer release. First stops at the first reply. The same inputs "
          "may already have been serialized. Complete bytes remain live until the full "
          "clock stops. Preparation and checks occur separately. Discard one warmup, take "
          "medians of eight balanced observations and sum them. Use only matched streams. "
          "Ratios above one favor Joint. Min and max use the individual stream ratios. "
          "Best is the fastest compatible general library on each stream.\n")
    sizes, full, first, excluded, builds, details, variation = [], [], [], [], [], [], []
    for group in ("sealed", "documents", "scale", "development"):
        path = group + ".json"
        data = s.verify(s.t.read(s.HERE / path))
        s.t.need(data["group"] == group, "group")
        stats = [c["info"]["stats"] for c in data["cases"].values()]
        totals = [sum(x[k] for x in stats) for k in ("frames", "fields", "wire_bytes")]
        sizes.append([f"[{group}]({path})", data["python"], len(stats), *(f"{v:,}" for v in totals)])
        for label in s.SOURCES:
            build = data["builds"][label]
            builds.append([group, label, ms(build["build_ns"]), ms(build["load_ns"])])
        for key, case in data["cases"].items():
            for label, why in case["excluded"].items():
                excluded.append([group, key, label, why["frame"], why["issue"]])
            if group == "sealed":
                for label in ("orjson", "A", winner):
                    raw = [r["ns"][label][1] for r in case["rounds"][1:] if label in r["ns"]]
                    if raw:
                        variation.append([key, label, *(micros(n) for n in (min(raw), median(raw), max(raw)))])
        for column, output in ((1, full), (0, first)):
            rows = s.costs(data, column)
            for row in rows.values():
                row["Best"] = min(row[m] for m in s.first.CONTROLS if m in row)
            for base in ("orjson", "A", "Best", "json", "ujson", "B", "Reuse", "Strings"):
                values = [row for row in rows.values() if base in row]
                if not values:
                    continue
                a, b = [sum(r[m] for r in values) for m in (base, winner)]
                ratios = [r[base]/r[winner] for r in values]
                output.append([group, base, len(values), micros(a), micros(b), ratio(a/b),
                               sum(v > 1 for v in ratios), ratio(min(ratios)), ratio(max(ratios))])
            if column:
                for key, r in sorted(rows.items()):
                    details.append([group, key, *(micros(r[m]) if m in r else "—" for m in s.METHODS)])
    table(["Group", "CPython", "Streams", "Records", "Fields", "Bytes"], sizes)
    if excluded:
        table(["Group", "Stream", "Library", "Frame", "Reason"], excluded)
    else:
        print("No exclusions. Every measured method matched every expected byte.\n")
    cols = ["Group", "Baseline", "N", "Baseline µs", "Joint µs", "Ratio", "Wins", "Min", "Max"]
    for name, rows in (("Complete streams", full), ("Through the first reply", first)):
        print(f"## {name}\n")
        table(cols, rows)
    print("## Variation in the ten new streams\n")
    print("Minimum, median and maximum of the eight scored full runs. "
          "These ranges show observed variation without assigning a cause.\n")
    table(["Stream", "Method", "Min µs", "Median µs", "Max µs"], variation)
    print("## Full medians by stream in microseconds\n")
    table(["Group", "Stream", *s.METHODS], details)
    print("## Compilation and loading outside timing\n")
    table(["Group", "Method", "Build ms", "Load ms"], builds)


if __name__ == "__main__":
    main()
